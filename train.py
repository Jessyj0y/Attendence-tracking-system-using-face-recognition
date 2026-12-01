"""
Vision Role - AI Attendance Tracking System
Face Training Module
Trains LBPH Face Recognizer using collected dataset
"""

import cv2
import os
import numpy as np
import pickle
import json
from datetime import datetime
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class FaceTrainer:
    def __init__(self):
        self.dataset_path = "dataset"
        self.models_path = "models"
        self.students_file = "students.json"
        self.model_file = os.path.join(self.models_path, "face_trainer.yml")
        self.labels_file = os.path.join(self.models_path, "labels.pickle")
        self.students_file_updated = os.path.join(self.models_path, "students_updated.json")
        
        # Ensure models directory exists
        os.makedirs(self.models_path, exist_ok=True)
        
        # Initialize LBPH Face Recognizer
        self.recognizer = cv2.face.LBPHFaceRecognizer_create(
            radius=2,
            neighbors=8,
            grid_x=8,
            grid_y=8,
            threshold=100.0
        )
        
        # Load students data
        self.load_students()
        
    def load_students(self):
        """Load existing students data from JSON file"""
        try:
            with open(self.students_file, 'r') as f:
                self.students = json.load(f)
            logger.info(f"Loaded {len(self.students)} students from database")
        except FileNotFoundError:
            logger.error("Students database file not found!")
            self.students = {}
            
    def prepare_training_data(self):
        """Prepare training data from dataset folders"""
        faces = []
        labels = []
        label_dict = {}
        current_label = 0
        
        logger.info("Preparing training data...")
        
        # Check if dataset exists
        if not os.path.exists(self.dataset_path):
            logger.error("Dataset directory not found!")
            return None, None, None
            
        # Iterate through each student folder
        for student_id, student_info in self.students.items():
            name = student_info['name']
            student_folder = os.path.join(self.dataset_path, f"{name}_{student_id}")
            
            if not os.path.exists(student_folder):
                logger.warning(f"Dataset folder not found for {name} (ID: {student_id})")
                continue
                
            # Get all image files
            image_files = [f for f in os.listdir(student_folder) if f.endswith('.jpg') or f.endswith('.png')]
            
            if not image_files:
                logger.warning(f"No images found for {name} (ID: {student_id})")
                continue
                
            logger.info(f"Processing {len(image_files)} images for {name}")
            
            # Process each image
            for image_file in image_files:
                image_path = os.path.join(student_folder, image_file)
                
                try:
                    # Read and process image
                    img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
                    if img is None:
                        logger.warning(f"Could not read image: {image_path}")
                        continue
                        
                    # Resize to standard size
                    img = cv2.resize(img, (200, 200))
                    
                    # Apply histogram equalization
                    img = cv2.equalizeHist(img)
                    
                    # Add to training data
                    faces.append(img)
                    labels.append(current_label)
                    
                except Exception as e:
                    logger.error(f"Error processing image {image_path}: {str(e)}")
                    continue
                    
            # Add to label dictionary
            label_dict[current_label] = {
                'name': name,
                'id': student_id
            }
            current_label += 1
            
        logger.info(f"Total training samples: {len(faces)}")
        logger.info(f"Total students: {len(label_dict)}")
        
        if len(faces) == 0:
            logger.error("No training data available!")
            return None, None, None
            
        return faces, labels, label_dict
    
    def train_model(self):
        """Train the face recognition model"""
        logger.info("Starting face recognition model training...")
        
        # Prepare training data
        faces, labels, label_dict = self.prepare_training_data()
        
        if faces is None:
            logger.error("Failed to prepare training data!")
            return False
            
        try:
            # Convert to numpy arrays
            faces = np.array(faces)
            labels = np.array(labels)
            
            logger.info(f"Training model with {len(faces)} samples...")
            
            # Train the recognizer
            self.recognizer.train(faces, labels)
            
            # Save the trained model
            self.recognizer.save(self.model_file)
            logger.info(f"Model saved to {self.model_file}")
            
            # Save labels dictionary
            with open(self.labels_file, 'wb') as f:
                pickle.dump(label_dict, f)
            logger.info(f"Labels saved to {self.labels_file}")
            
            # Save updated students info
            with open(self.students_file_updated, 'w') as f:
                json.dump(self.students, f, indent=4)
            logger.info(f"Updated students info saved to {self.students_file_updated}")
            
            logger.info("Model training completed successfully!")
            return True
            
        except Exception as e:
            logger.error(f"Error during training: {str(e)}")
            return False
    
    def validate_model(self):
        """Validate the trained model with test images"""
        logger.info("Validating trained model...")
        
        try:
            # Load trained model
            self.recognizer.read(self.model_file)
            
            with open(self.labels_file, 'rb') as f:
                label_dict = pickle.load(f)
                
            logger.info(f"Model loaded successfully with {len(label_dict)} students")
            
            # Test with a few sample images
            correct_predictions = 0
            total_tests = 0
            
            for label, student_info in label_dict.items():
                name = student_info['name']
                student_id = student_info['id']
                student_folder = os.path.join(self.dataset_path, f"{name}_{student_id}")
                
                if not os.path.exists(student_folder):
                    continue
                    
                # Test with first 3 images of each student
                image_files = [f for f in os.listdir(student_folder) if f.endswith('.jpg')][:3]
                
                for image_file in image_files:
                    image_path = os.path.join(student_folder, image_file)
                    
                    try:
                        img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
                        img = cv2.resize(img, (200, 200))
                        img = cv2.equalizeHist(img)
                        
                        # Predict
                        label_predicted, confidence = self.recognizer.predict(img)
                        
                        if label_predicted == label:
                            correct_predictions += 1
                            
                        total_tests += 1
                        
                    except Exception as e:
                        logger.error(f"Error validating image {image_path}: {str(e)}")
                        continue
                        
            if total_tests > 0:
                accuracy = (correct_predictions / total_tests) * 100
                logger.info(f"Validation completed. Accuracy: {accuracy:.2f}% ({correct_predictions}/{total_tests})")
                return accuracy
            else:
                logger.warning("No validation tests performed!")
                return 0
                
        except Exception as e:
            logger.error(f"Error during validation: {str(e)}")
            return 0
    
    def get_training_stats(self):
        """Get training statistics"""
        stats = {
            'total_students': len(self.students),
            'total_images': 0,
            'students_with_images': 0,
            'training_complete': False
        }
        
        for student_id, student_info in self.students.items():
            name = student_info['name']
            student_folder = os.path.join(self.dataset_path, f"{name}_{student_id}")
            
            if os.path.exists(student_folder):
                image_files = [f for f in os.listdir(student_folder) if f.endswith('.jpg')]
                image_count = len(image_files)
                stats['total_images'] += image_count
                
                if image_count > 0:
                    stats['students_with_images'] += 1
        
        # Check if model exists
        if os.path.exists(self.model_file) and os.path.exists(self.labels_file):
            stats['training_complete'] = True
            
        return stats
    
    def retrain_model(self):
        """Retrain the model from scratch"""
        logger.info("Retraining model from scratch...")
        
        # Remove existing model files
        if os.path.exists(self.model_file):
            os.remove(self.model_file)
            logger.info("Removed existing model file")
            
        if os.path.exists(self.labels_file):
            os.remove(self.labels_file)
            logger.info("Removed existing labels file")
            
        # Train new model
        return self.train_model()

def main():
    """Main function for training"""
    trainer = FaceTrainer()
    
    print("=== Vision Role - Face Training System ===\n")
    
    # Show training statistics
    stats = trainer.get_training_stats()
    print("Training Statistics:")
    print(f"Total Students: {stats['total_students']}")
    print(f"Students with Images: {stats['students_with_images']}")
    print(f"Total Images: {stats['total_images']}")
    print(f"Model Trained: {'Yes' if stats['training_complete'] else 'No'}")
    print()
    
    if stats['students_with_images'] == 0:
        print("No training data available! Please collect dataset first.")
        return
    
    # Train model
    print("Starting model training...")
    success = trainer.train_model()
    
    if success:
        print("\nModel training completed successfully!")
        
        # Validate model
        accuracy = trainer.validate_model()
        print(f"Model validation accuracy: {accuracy:.2f}%")
        
        if accuracy > 70:
            print("Model is ready for use!")
        else:
            print("Warning: Low accuracy detected. Consider collecting more images.")
    else:
        print("Model training failed!")

if __name__ == "__main__":
    main()
