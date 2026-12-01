"""
Vision Role - AI Attendance Tracking System
Main Application Entry Point
Unified interface for all system components
"""

import os
import sys
import threading
import time
from datetime import datetime
import argparse
from dataset import DatasetCollector
from train import FaceTrainer
from recognize import FaceRecognizer
from attendance import AttendanceManager
from dashboard import app as dashboard_app
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class VisionRoleSystem:
    def __init__(self):
        self.dataset_collector = DatasetCollector()
        self.face_trainer = FaceTrainer()
        self.face_recognizer = None
        self.attendance_manager = AttendanceManager()
        self.dashboard_thread = None
        self.monitoring_active = False
        
    def check_system_status(self):
        """Check system status and readiness"""
        print("\n=== Vision Role System Status ===")
        
        # Check if students exist
        if self.dataset_collector.students:
            print(f"✓ Students registered: {len(self.dataset_collector.students)}")
        else:
            print("✗ No students registered")
            return False
        
        # Check if model is trained
        model_exists = os.path.exists("models/face_trainer.yml")
        labels_exist = os.path.exists("models/labels.pickle")
        
        if model_exists and labels_exist:
            print("✓ Face recognition model trained")
        else:
            print("✗ Face recognition model not trained")
            return False
        
        # Check if camera is available
        try:
            import cv2
            cap = cv2.VideoCapture(0)
            if cap.isOpened():
                print("✓ Camera available")
                cap.release()
            else:
                print("✗ Camera not available")
                return False
        except:
            print("✗ Camera check failed")
            return False
        
        print("✓ System ready for operation")
        return True
    
    def setup_new_system(self):
        """Setup a new system from scratch"""
        print("\n=== Vision Role System Setup ===")
        print("This will guide you through setting up a new attendance system.")
        
        # Step 1: Add students
        print("\nStep 1: Add Students")
        self.dataset_collector.interactive_mode()
        
        # Step 2: Train model
        if self.dataset_collector.students:
            print("\nStep 2: Train Face Recognition Model")
            success = self.face_trainer.train_model()
            if success:
                print("✓ Model training completed successfully")
            else:
                print("✗ Model training failed")
                return False
        else:
            print("No students to train model with")
            return False
        
        return True
    
    def run_dashboard(self, port=5000):
        """Run the web dashboard"""
        print(f"\nStarting Vision Role Dashboard on http://localhost:{port}")
        print("Login credentials:")
        print("  Username: admin, Password: admin123")
        print("  Username: teacher, Password: teacher123")
        
        # Run dashboard in separate thread
        def run_app():
            dashboard_app.run(debug=False, host='0.0.0.0', port=port)
        
        self.dashboard_thread = threading.Thread(target=run_app, daemon=True)
        self.dashboard_thread.start()
        
        # Give dashboard time to start
        time.sleep(2)
        return True
    
    def run_attendance_monitoring(self):
        """Run real-time attendance monitoring"""
        if not self.check_system_status():
            print("System not ready. Please run setup first.")
            return False
        
        print("\nStarting Real-Time Attendance Monitoring...")
        print("Controls:")
        print("  - 'q': Quit monitoring")
        print("  - 'r': Reset session")
        print("  - 's': Show attendance summary")
        
        # Initialize face recognizer
        self.face_recognizer = FaceRecognizer()
        
        # Run monitoring
        attendance_data = self.face_recognizer.run_continuous_monitoring()
        
        # Save attendance data
        if attendance_data:
            print(f"\nSaving attendance data for {len(attendance_data)} students...")
            for student in attendance_data:
                self.attendance_manager.mark_attendance(
                    student['id'], 
                    student['name'], 
                    85.0,  # Default confidence
                    student['time']
                )
            
            # Create Excel report
            excel_file = self.attendance_manager.create_attendance_excel()
            print(f"Attendance report saved: {excel_file}")
        
        return True
    
    def run_complete_system(self):
        """Run the complete system with dashboard and monitoring"""
        print("\n=== Vision Role Complete System ===")
        
        if not self.check_system_status():
            print("System not ready. Running setup...")
            if not self.setup_new_system():
                print("Setup failed. Exiting.")
                return
        
        # Start dashboard
        if self.run_dashboard():
            print("✓ Dashboard started")
            
            # Ask user what to do next
            while True:
                print("\nOptions:")
                print("1. Start Attendance Monitoring")
                print("2. Add New Student")
                print("3. Retrain Model")
                print("4. View Attendance Reports")
                print("5. Exit")
                
                choice = input("Enter your choice (1-5): ").strip()
                
                if choice == '1':
                    self.run_attendance_monitoring()
                elif choice == '2':
                    self.dataset_collector.interactive_mode()
                elif choice == '3':
                    print("Retraining model...")
                    self.face_trainer.retrain_model()
                elif choice == '4':
                    self.show_attendance_reports()
                elif choice == '5':
                    print("Exiting Vision Role System...")
                    break
                else:
                    print("Invalid choice!")
    
    def show_attendance_reports(self):
        """Show attendance reports"""
        print("\n=== Attendance Reports ===")
        
        # Get today's summary
        today = datetime.now().strftime('%Y-%m-%d')
        summary = self.attendance_manager.get_attendance_summary(today)
        
        print(f"\nToday's Attendance ({today}):")
        print(f"Total Students: {summary['total_students']}")
        print(f"Present: {summary['present_students']}")
        print(f"Absent: {summary['absent_students']}")
        print(f"Attendance Rate: {summary['attendance_rate']}%")
        
        if summary['present_students_list']:
            print("\nPresent Students:")
            for student in summary['present_students_list']:
                print(f"  - {student['name']} (ID: {student['id']}) at {student['time']}")
        
        # Ask if user wants to export
        export = input("\nExport to Excel? (y/n): ").strip().lower()
        if export == 'y':
            excel_file = self.attendance_manager.create_attendance_excel()
            print(f"Excel report exported: {excel_file}")

def main():
    """Main function with command line interface"""
    parser = argparse.ArgumentParser(description='Vision Role - AI Attendance Tracking System')
    parser.add_argument('--mode', choices=['setup', 'monitor', 'dashboard', 'complete'], 
                       default='complete', help='System mode')
    parser.add_argument('--port', type=int, default=5000, help='Dashboard port')
    parser.add_argument('--confidence', type=int, default=70, help='Face recognition confidence threshold')
    
    args = parser.parse_args()
    
    # Create system instance
    system = VisionRoleSystem()
    
    print("=== Vision Role - AI Attendance Tracking System ===")
    print("Version 1.0.0")
    print("Advanced Face Recognition Attendance System")
    
    try:
        if args.mode == 'setup':
            system.setup_new_system()
        elif args.mode == 'monitor':
            system.run_attendance_monitoring()
        elif args.mode == 'dashboard':
            system.run_dashboard(args.port)
            print(f"Dashboard running on http://localhost:{args.port}")
            print("Press Ctrl+C to stop")
            try:
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                print("\nDashboard stopped")
        elif args.mode == 'complete':
            system.run_complete_system()
    
    except KeyboardInterrupt:
        print("\nSystem stopped by user")
    except Exception as e:
        logger.error(f"System error: {str(e)}")
        print(f"Error: {str(e)}")

if __name__ == "__main__":
    main()
