"""
Vision Role - AI Attendance Tracking System
Dataset Collection Module
Captures student images via webcam for face recognition training
"""

import cv2
import os
import numpy as np
from datetime import datetime
import json

class DatasetCollector:
    def __init__(self):
        self.face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        self.dataset_path = "dataset"
        self.students_file = "students.json"
        self.images_per_student = 30
        self.face_size = (200, 200)
        
        # Load existing students data
        self.load_students()
        
    def load_students(self):
        """Load existing students data from JSON file"""
        try:
            with open(self.students_file, 'r') as f:
                self.students = json.load(f)
        except FileNotFoundError:
            self.students = {}
            
    def save_students(self):
        """Save students data to JSON file"""
        with open(self.students_file, 'w') as f:
            json.dump(self.students, f, indent=4)
    
    def add_student(self, name, student_id):
        """Add a new student to the database"""
        if student_id in self.students:
            print(f"Student ID {student_id} already exists!")
            return False
            
        self.students[student_id] = {
            'name': name,
            'id': student_id,
            'created_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'images_count': 0
        }
        self.save_students()
        
        # Create student folder
        student_folder = os.path.join(self.dataset_path, f"{name}_{student_id}")
        os.makedirs(student_folder, exist_ok=True)
        
        print(f"Student {name} (ID: {student_id}) added successfully!")
        return True
    
    def collect_dataset(self, student_id):
        """Collect face images for a specific student"""
        if student_id not in self.students:
            print(f"Student ID {student_id} not found!")
            return False
            
        student_info = self.students[student_id]
        name = student_info['name']
        student_folder = os.path.join(self.dataset_path, f"{name}_{student_id}")
        
        # Check existing images
        existing_images = len([f for f in os.listdir(student_folder) if f.endswith('.jpg')])
        if existing_images >= self.images_per_student:
            print(f"Dataset for {name} already complete ({existing_images} images)")
            return True
            
        print(f"\n=== Collecting Dataset for {name} (ID: {student_id}) ===")
        print(f"Existing images: {existing_images}/{self.images_per_student}")
        print("Position your face in the rectangle and press SPACE to capture")
        print("Press 'q' to quit\n")
        
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            print("Error: Could not open camera!")
            return False
            
        count = existing_images
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
                
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = self.face_cascade.detectMultiScale(gray, 1.3, 5)
            
            # Draw face detection rectangle
            for (x, y, w, h) in faces:
                cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
                cv2.putText(frame, f"Images: {count}/{self.images_per_student}", 
                           (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
            
            cv2.imshow('Dataset Collection', frame)
            
            key = cv2.waitKey(1) & 0xFF
            if key == ord(' '):
                if len(faces) > 0:
                    # Save the face image
                    for (x, y, w, h) in faces:
                        face_img = gray[y:y+h, x:x+w]
                        face_img = cv2.resize(face_img, self.face_size)
                        
                        # Apply histogram equalization for better lighting
                        face_img = cv2.equalizeHist(face_img)
                        
                        image_path = os.path.join(student_folder, f"{name}_{count+1}.jpg")
                        cv2.imwrite(image_path, face_img)
                        count += 1
                        print(f"Captured image {count}/{self.images_per_student}")
                        
                        if count >= self.images_per_student:
                            print("Dataset collection complete!")
                            break
                else:
                    print("No face detected! Please position your face properly.")
                    
            elif key == ord('q'):
                break
                
            if count >= self.images_per_student:
                break
        
        cap.release()
        cv2.destroyAllWindows()
        
        # Update student info
        self.students[student_id]['images_count'] = count
        self.save_students()
        
        print(f"Dataset collection completed for {name}. Total images: {count}")
        return True
    
    def list_students(self):
        """List all registered students"""
        print("\n=== Registered Students ===")
        if not self.students:
            print("No students registered yet!")
            return
            
        for student_id, info in self.students.items():
            print(f"ID: {student_id} | Name: {info['name']} | Images: {info['images_count']}")
    
    def delete_student(self, student_id):
        """Delete a student and their dataset"""
        if student_id not in self.students:
            print(f"Student ID {student_id} not found!")
            return False
            
        student_info = self.students[student_id]
        name = student_info['name']
        student_folder = os.path.join(self.dataset_path, f"{name}_{student_id}")
        
        # Delete folder if exists
        if os.path.exists(student_folder):
            import shutil
            shutil.rmtree(student_folder)
            print(f"Deleted dataset folder: {student_folder}")
        
        # Remove from students data
        del self.students[student_id]
        self.save_students()
        
        print(f"Student {name} (ID: {student_id}) deleted successfully!")
        return True
    
    def interactive_mode(self):
        """Interactive command-line interface"""
        print("=== Vision Role - Dataset Collection System ===")
        print("1. Add new student")
        print("2. Collect dataset for student")
        print("3. List all students")
        print("4. Delete student")
        print("5. Exit")
        
        while True:
            choice = input("\nEnter your choice (1-5): ").strip()
            
            if choice == '1':
                name = input("Enter student name: ").strip()
                student_id = input("Enter student ID: ").strip()
                self.add_student(name, student_id)
                
            elif choice == '2':
                student_id = input("Enter student ID: ").strip()
                self.collect_dataset(student_id)
                
            elif choice == '3':
                self.list_students()
                
            elif choice == '4':
                student_id = input("Enter student ID to delete: ").strip()
                confirm = input(f"Are you sure you want to delete student {student_id}? (y/n): ").strip().lower()
                if confirm == 'y':
                    self.delete_student(student_id)
                    
            elif choice == '5':
                print("Exiting...")
                break
                
            else:
                print("Invalid choice! Please try again.")

def main():
    collector = DatasetCollector()
    collector.interactive_mode()

if __name__ == "__main__":
    main()
