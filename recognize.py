"""
Vision Role - AI Attendance Tracking System
Real-Time Face Recognition Module
Continuously monitors and recognizes faces for attendance tracking
"""

import cv2
import os
import pickle
import json
import numpy as np
from datetime import datetime, timedelta
import threading
import time
import logging
from collections import defaultdict, deque

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class FaceRecognizer:
    def __init__(self, confidence_threshold=70):
        self.confidence_threshold = confidence_threshold
        self.models_path = "models"
        self.model_file = os.path.join(self.models_path, "face_trainer.yml")
        self.labels_file = os.path.join(self.models_path, "labels.pickle")
        self.students_file = os.path.join(self.models_path, "students_updated.json")
        
        # Face detection cascade
        self.face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        
        # Initialize recognizer
        self.recognizer = cv2.face.LBPHFaceRecognizer_create()
        
        # Load trained model
        self.load_model()
        
        # Attendance tracking
        self.attendance_marked = set()  # Track attendance for current session
        self.session_start = datetime.now()
        self.recognized_faces = deque(maxlen=10)  # Store recent recognitions for stability
        self.current_students = set()  # Currently present students
        
        # Statistics
        self.total_detections = 0
        self.successful_recognitions = 0
        self.session_stats = {
            'start_time': self.session_start,
            'total_students': 0,
            'present_students': 0,
            'absent_students': 0,
            'attendance_rate': 0
        }
        
        # Thread lock for thread safety
        self.lock = threading.Lock()
        
    def load_model(self):
        """Load the trained face recognition model"""
        try:
            if os.path.exists(self.model_file):
                self.recognizer.read(self.model_file)
                logger.info("Face recognition model loaded successfully")
            else:
                logger.error("Trained model not found! Please train the model first.")
                return False
                
            if os.path.exists(self.labels_file):
                with open(self.labels_file, 'rb') as f:
                    self.labels = pickle.load(f)
                logger.info(f"Labels loaded for {len(self.labels)} students")
            else:
                logger.error("Labels file not found!")
                return False
                
            if os.path.exists(self.students_file):
                with open(self.students_file, 'r') as f:
                    self.students_data = json.load(f)
                logger.info(f"Students data loaded for {len(self.students_data)} students")
            else:
                logger.error("Students data file not found!")
                return False
                
            return True
            
        except Exception as e:
            logger.error(f"Error loading model: {str(e)}")
            return False
    
    def detect_faces(self, frame):
        """Detect faces in the frame"""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = self.face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(30, 30)
        )
        return faces, gray
    
    def recognize_face(self, face_img):
        """Recognize a face and return label and confidence"""
        try:
            # Resize face to standard size
            face_img = cv2.resize(face_img, (200, 200))
            
            # Apply histogram equalization
            face_img = cv2.equalizeHist(face_img)
            
            # Predict
            label, confidence = self.recognizer.predict(face_img)
            
            # Convert confidence to percentage (lower is better in LBPH)
            confidence_percentage = (100 - confidence) if confidence < 100 else 0
            
            return label, confidence_percentage
            
        except Exception as e:
            logger.error(f"Error recognizing face: {str(e)}")
            return None, 0
    
    def get_student_info(self, label):
        """Get student information from label"""
        if label in self.labels:
            student_info = self.labels[label]
            return student_info['name'], student_info['id']
        return "Unknown", "Unknown"
    
    def mark_attendance(self, student_id, student_name):
        """Mark attendance for a student"""
        with self.lock:
            if student_id not in self.attendance_marked:
                self.attendance_marked.add(student_id)
                self.current_students.add(student_id)
                
                # Log attendance
                timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                logger.info(f"Attendance marked: {student_name} (ID: {student_id}) at {timestamp}")
                
                return True
            return False
    
    def update_session_stats(self):
        """Update session statistics"""
        with self.lock:
            self.session_stats['total_students'] = len(self.students_data)
            self.session_stats['present_students'] = len(self.current_students)
            self.session_stats['absent_students'] = self.session_stats['total_students'] - self.session_stats['present_students']
            
            if self.session_stats['total_students'] > 0:
                self.session_stats['attendance_rate'] = (self.session_stats['present_students'] / self.session_stats['total_students']) * 100
    
    def process_frame(self, frame):
        """Process a single frame for face detection and recognition"""
        faces, gray = self.detect_faces(frame)
        self.total_detections += len(faces)
        
        recognized_students = []
        
        for (x, y, w, h) in faces:
            # Extract face ROI
            face_roi = gray[y:y+h, x:x+w]
            
            # Recognize face
            label, confidence = self.recognize_face(face_roi)
            
            if label is not None and confidence >= self.confidence_threshold:
                name, student_id = self.get_student_info(label)
                
                # Add to recent recognitions for stability
                self.recognized_faces.append((student_id, confidence))
                
                # Check if this recognition is stable (appears multiple times)
                recent_count = sum(1 for sid, conf in self.recognized_faces if sid == student_id)
                
                if recent_count >= 3:  # Require 3 recent detections
                    # Mark attendance
                    if self.mark_attendance(student_id, name):
                        recognized_students.append({
                            'name': name,
                            'id': student_id,
                            'confidence': confidence,
                            'position': (x, y, w, h),
                            'status': 'NEW'
                        })
                    else:
                        recognized_students.append({
                            'name': name,
                            'id': student_id,
                            'confidence': confidence,
                            'position': (x, y, w, h),
                            'status': 'ALREADY'
                        })
                    
                    self.successful_recognitions += 1
                    
                    # Draw bounding box and info
                    cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
                    cv2.putText(frame, f"{name} ({confidence:.1f}%)", 
                               (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                else:
                    # Draw bounding box with "Detecting..." status
                    cv2.rectangle(frame, (x, y), (x+w, y+h), (255, 255, 0), 2)
                    cv2.putText(frame, "Detecting...", 
                               (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
            else:
                # Unknown face
                cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 0, 255), 2)
                cv2.putText(frame, "Unknown", 
                           (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        
        # Update statistics
        self.update_session_stats()
        
        return frame, recognized_students
    
    def draw_info_panel(self, frame):
        """Draw information panel on the frame"""
        height, width = frame.shape[:2]
        
        # Create semi-transparent overlay
        overlay = frame.copy()
        cv2.rectangle(overlay, (10, 10), (width-10, 150), (0, 0, 0), -1)
        frame = cv2.addWeighted(frame, 0.7, overlay, 0.3, 0)
        
        # Draw statistics
        cv2.putText(frame, f"Session: {self.session_start.strftime('%H:%M:%S')}", 
                   (20, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        cv2.putText(frame, f"Present: {self.session_stats['present_students']}/{self.session_stats['total_students']}", 
                   (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        cv2.putText(frame, f"Attendance Rate: {self.session_stats['attendance_rate']:.1f}%", 
                   (20, 85), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        cv2.putText(frame, f"Confidence Threshold: {self.confidence_threshold}%", 
                   (20, 110), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        cv2.putText(frame, f"Press 'q' to quit, 'r' to reset session", 
                   (20, 135), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)
        
        return frame
    
    def reset_session(self):
        """Reset the current session"""
        with self.lock:
            self.attendance_marked.clear()
            self.current_students.clear()
            self.recognized_faces.clear()
            self.session_start = datetime.now()
            self.session_stats['start_time'] = self.session_start
            logger.info("Session reset")
    
    def get_attendance_data(self):
        """Get current attendance data"""
        with self.lock:
            attendance_list = []
            for student_id in self.attendance_marked:
                if student_id in self.students_data:
                    student_info = self.students_data[student_id]
                    attendance_list.append({
                        'name': student_info['name'],
                        'id': student_id,
                        'time': self.session_start.strftime('%H:%M:%S'),
                        'date': datetime.now().strftime('%Y-%m-%d')
                    })
            return attendance_list
    
    def run_continuous_monitoring(self):
        """Run continuous face recognition monitoring"""
        if not self.load_model():
            print("Error: Could not load trained model!")
            return
        
        print("=== Vision Role - Continuous Face Recognition ===")
        print("Starting real-time face recognition...")
        print(f"Confidence Threshold: {self.confidence_threshold}%")
        print("Press 'q' to quit, 'r' to reset session")
        print()
        
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            print("Error: Could not open camera!")
            return
        
        # Set camera properties
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        cap.set(cv2.CAP_PROP_FPS, 30)
        
        try:
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                # Flip frame horizontally (mirror effect)
                frame = cv2.flip(frame, 1)
                
                # Process frame for face detection and recognition
                processed_frame, recognized_students = self.process_frame(frame)
                
                # Draw information panel
                processed_frame = self.draw_info_panel(processed_frame)
                
                # Show frame
                cv2.imshow('Vision Role - Face Recognition Attendance', processed_frame)
                
                # Handle keyboard input
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    break
                elif key == ord('r'):
                    self.reset_session()
                    print("Session reset!")
                elif key == ord('s'):
                    # Save current attendance
                    attendance_data = self.get_attendance_data()
                    print(f"Current attendance: {len(attendance_data)} students")
                    for student in attendance_data:
                        print(f"  - {student['name']} (ID: {student['id']})")
        
        except KeyboardInterrupt:
            print("\nMonitoring stopped by user")
        
        finally:
            cap.release()
            cv2.destroyAllWindows()
            
            # Print final statistics
            print("\n=== Session Summary ===")
            print(f"Session Duration: {datetime.now() - self.session_start}")
            print(f"Total Detections: {self.total_detections}")
            print(f"Successful Recognitions: {self.successful_recognitions}")
            print(f"Students Present: {len(self.attendance_marked)}")
            print(f"Attendance Rate: {self.session_stats['attendance_rate']:.1f}%")
            
            # Return attendance data
            return self.get_attendance_data()

def main():
    """Main function"""
    recognizer = FaceRecognizer(confidence_threshold=70)
    attendance_data = recognizer.run_continuous_monitoring()
    
    if attendance_data:
        print(f"\nAttendance data for {len(attendance_data)} students:")
        for student in attendance_data:
            print(f"  - {student['name']} (ID: {student['id']}) at {student['time']}")

if __name__ == "__main__":
    main()
