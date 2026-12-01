"""
Vision Role - AI Attendance Tracking System
Attendance Logging Module
Handles attendance storage, Excel export, and attendance management
"""

import pandas as pd
import os
import json
from datetime import datetime, timedelta
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
import logging
from collections import defaultdict
import threading

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class AttendanceManager:
    def __init__(self):
        self.attendance_data_path = "attendance_data"
        self.students_file = "models/students_updated.json"
        self.current_session_file = os.path.join(self.attendance_data_path, "current_session.json")
        self.attendance_log_file = os.path.join(self.attendance_data_path, "attendance_log.json")
        
        # Ensure attendance data directory exists
        os.makedirs(self.attendance_data_path, exist_ok=True)
        
        # Load students data
        self.load_students()
        
        # Thread lock for thread safety
        self.lock = threading.Lock()
        
    def load_students(self):
        """Load students data from file"""
        try:
            with open(self.students_file, 'r') as f:
                self.students_data = json.load(f)
            logger.info(f"Loaded {len(self.students_data)} students")
        except FileNotFoundError:
            logger.error("Students data file not found!")
            self.students_data = {}
    
    def create_attendance_excel(self, date=None):
        """Create or update attendance Excel file for a specific date"""
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')
        
        excel_file = os.path.join(self.attendance_data_path, f"attendance_{date}.xlsx")
        
        # Load existing attendance for the date
        attendance_data = self.get_attendance_by_date(date)
        
        # Create DataFrame
        df_data = []
        for student_id, info in self.students_data.items():
            attendance_info = attendance_data.get(student_id, {
                'status': 'Absent',
                'time': '-',
                'confidence': 0
            })
            
            df_data.append({
                'Student ID': student_id,
                'Name': info['name'],
                'Status': attendance_info['status'],
                'Time': attendance_info['time'],
                'Confidence (%)': attendance_info['confidence']
            })
        
        # Sort by name
        df = pd.DataFrame(df_data)
        df = df.sort_values('Name')
        
        # Create Excel file with formatting
        with pd.ExcelWriter(excel_file, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Attendance', index=False)
            
            # Get the workbook and worksheet
            workbook = writer.book
            worksheet = writer.sheets['Attendance']
            
            # Format headers
            header_font = Font(bold=True, color='FFFFFF')
            header_fill = PatternFill(start_color='366092', end_color='366092', fill_type='solid')
            
            for cell in worksheet[1]:
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = Alignment(horizontal='center')
            
            # Format data rows
            for row in range(2, worksheet.max_row + 1):
                status_cell = worksheet.cell(row=row, column=3)  # Status column
                
                if status_cell.value == 'Present':
                    status_cell.fill = PatternFill(start_color='C6EFCE', end_color='C6EFCE', fill_type='solid')
                elif status_cell.value == 'Absent':
                    status_cell.fill = PatternFill(start_color='FFC7CE', end_color='FFC7CE', fill_type='solid')
                
                # Center align all cells
                for col in range(1, worksheet.max_column + 1):
                    worksheet.cell(row=row, column=col).alignment = Alignment(horizontal='center')
            
            # Auto-adjust column widths
            for column in worksheet.columns:
                max_length = 0
                column_letter = column[0].column_letter
                
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                
                adjusted_width = min(max_length + 2, 20)
                worksheet.column_dimensions[column_letter].width = adjusted_width
        
        logger.info(f"Attendance Excel file created: {excel_file}")
        return excel_file
    
    def mark_attendance(self, student_id, student_name, confidence, time=None):
        """Mark attendance for a student"""
        if time is None:
            time = datetime.now().strftime('%H:%M:%S')
        
        date = datetime.now().strftime('%Y-%m-%d')
        
        with self.lock:
            # Load attendance log
            attendance_log = self.load_attendance_log()
            
            # Initialize date entry if not exists
            if date not in attendance_log:
                attendance_log[date] = {}
            
            # Mark attendance
            attendance_log[date][student_id] = {
                'name': student_name,
                'status': 'Present',
                'time': time,
                'confidence': confidence,
                'marked_at': datetime.now().isoformat()
            }
            
            # Save attendance log
            self.save_attendance_log(attendance_log)
            
            logger.info(f"Attendance marked: {student_name} (ID: {student_id}) at {time}")
            return True
    
    def load_attendance_log(self):
        """Load attendance log from file"""
        try:
            with open(self.attendance_log_file, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            return {}
    
    def save_attendance_log(self, attendance_log):
        """Save attendance log to file"""
        with open(self.attendance_log_file, 'w') as f:
            json.dump(attendance_log, f, indent=4)
    
    def get_attendance_by_date(self, date):
        """Get attendance data for a specific date"""
        attendance_log = self.load_attendance_log()
        
        if date in attendance_log:
            return attendance_log[date]
        else:
            # Return all students as absent
            return {student_id: {'status': 'Absent', 'time': '-', 'confidence': 0} 
                   for student_id in self.students_data.keys()}
    
    def get_attendance_summary(self, date=None):
        """Get attendance summary for a specific date"""
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')
        
        attendance_data = self.get_attendance_by_date(date)
        
        present_count = sum(1 for info in attendance_data.values() if info['status'] == 'Present')
        total_count = len(self.students_data)
        absent_count = total_count - present_count
        attendance_rate = (present_count / total_count * 100) if total_count > 0 else 0
        
        return {
            'date': date,
            'total_students': total_count,
            'present_students': present_count,
            'absent_students': absent_count,
            'attendance_rate': round(attendance_rate, 2),
            'present_students_list': [
                {
                    'name': info['name'],
                    'id': student_id,
                    'time': info['time'],
                    'confidence': info['confidence']
                }
                for student_id, info in attendance_data.items() 
                if info['status'] == 'Present'
            ],
            'absent_students_list': [
                {
                    'name': self.students_data[student_id]['name'],
                    'id': student_id
                }
                for student_id in self.students_data.keys() 
                if student_id not in attendance_data or attendance_data[student_id]['status'] == 'Absent'
            ]
        }
    
    def get_weekly_attendance(self):
        """Get attendance data for the current week"""
        today = datetime.now()
        week_start = today - timedelta(days=today.weekday())
        
        weekly_data = []
        for i in range(7):
            date = (week_start + timedelta(days=i)).strftime('%Y-%m-%d')
            summary = self.get_attendance_summary(date)
            weekly_data.append(summary)
        
        return weekly_data
    
    def get_monthly_attendance(self, year=None, month=None):
        """Get attendance data for a specific month"""
        if year is None:
            year = datetime.now().year
        if month is None:
            month = datetime.now().month
        
        # Get all dates in the month
        start_date = datetime(year, month, 1)
        if month == 12:
            end_date = datetime(year + 1, 1, 1) - timedelta(days=1)
        else:
            end_date = datetime(year, month + 1, 1) - timedelta(days=1)
        
        monthly_data = []
        current_date = start_date
        
        while current_date <= end_date:
            date_str = current_date.strftime('%Y-%m-%d')
            # Skip weekends
            if current_date.weekday() < 5:  # Monday to Friday
                summary = self.get_attendance_summary(date_str)
                monthly_data.append(summary)
            current_date += timedelta(days=1)
        
        return monthly_data
    
    def get_student_attendance_history(self, student_id, days=30):
        """Get attendance history for a specific student"""
        attendance_log = self.load_attendance_log()
        history = []
        
        for i in range(days):
            date = (datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d')
            if date in attendance_log and student_id in attendance_log[date]:
                info = attendance_log[date][student_id]
                history.append({
                    'date': date,
                    'status': info['status'],
                    'time': info['time'],
                    'confidence': info['confidence']
                })
            else:
                history.append({
                    'date': date,
                    'status': 'Absent',
                    'time': '-',
                    'confidence': 0
                })
        
        return list(reversed(history))
    
    def export_attendance_report(self, start_date, end_date, output_file=None):
        """Export attendance report for a date range"""
        if output_file is None:
            output_file = os.path.join(self.attendance_data_path, f"attendance_report_{start_date}_to_{end_date}.xlsx")
        
        # Parse dates
        start = datetime.strptime(start_date, '%Y-%m-%d')
        end = datetime.strptime(end_date, '%Y-%m-%d')
        
        # Collect data
        report_data = []
        current_date = start
        
        while current_date <= end:
            date_str = current_date.strftime('%Y-%m-%d')
            if current_date.weekday() < 5:  # Weekdays only
                summary = self.get_attendance_summary(date_str)
                
                for student_id, info in self.students_data.items():
                    attendance_info = summary.get('attendance_data', {}).get(student_id, {
                        'status': 'Absent',
                        'time': '-',
                        'confidence': 0
                    })
                    
                    report_data.append({
                        'Date': date_str,
                        'Student ID': student_id,
                        'Name': info['name'],
                        'Status': attendance_info['status'],
                        'Time': attendance_info['time'],
                        'Confidence (%)': attendance_info['confidence']
                    })
            
            current_date += timedelta(days=1)
        
        # Create DataFrame and export
        df = pd.DataFrame(report_data)
        
        with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Attendance Report', index=False)
            
            # Format the Excel file
            workbook = writer.book
            worksheet = writer.sheets['Attendance Report']
            
            # Format headers
            header_font = Font(bold=True, color='FFFFFF')
            header_fill = PatternFill(start_color='366092', end_color='366092', fill_type='solid')
            
            for cell in worksheet[1]:
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = Alignment(horizontal='center')
            
            # Auto-adjust column widths
            for column in worksheet.columns:
                max_length = 0
                column_letter = column[0].column_letter
                
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                
                adjusted_width = min(max_length + 2, 20)
                worksheet.column_dimensions[column_letter].width = adjusted_width
        
        logger.info(f"Attendance report exported: {output_file}")
        return output_file
    
    def clear_attendance_data(self, date=None):
        """Clear attendance data for a specific date or all data"""
        if date:
            attendance_log = self.load_attendance_log()
            if date in attendance_log:
                del attendance_log[date]
                self.save_attendance_log(attendance_log)
                logger.info(f"Attendance data cleared for date: {date}")
        else:
            # Clear all attendance data
            if os.path.exists(self.attendance_log_file):
                os.remove(self.attendance_log_file)
            logger.info("All attendance data cleared")
    
    def get_attendance_statistics(self):
        """Get overall attendance statistics"""
        attendance_log = self.load_attendance_log()
        
        total_sessions = len(attendance_log)
        total_attendance = 0
        total_possible = 0
        
        for date, attendance_data in attendance_log.items():
            present_count = sum(1 for info in attendance_data.values() if info['status'] == 'Present')
            total_attendance += present_count
            total_possible += len(self.students_data)
        
        overall_rate = (total_attendance / total_possible * 100) if total_possible > 0 else 0
        
        return {
            'total_sessions': total_sessions,
            'total_attendance': total_attendance,
            'total_possible': total_possible,
            'overall_attendance_rate': round(overall_rate, 2)
        }

def main():
    """Main function for testing"""
    manager = AttendanceManager()
    
    print("=== Vision Role - Attendance Management System ===")
    
    # Test attendance marking
    print("\n1. Marking attendance for test students...")
    manager.mark_attendance("ST001", "John Doe", 85.5)
    manager.mark_attendance("ST002", "Jane Smith", 92.3)
    
    # Get today's summary
    print("\n2. Today's attendance summary:")
    summary = manager.get_attendance_summary()
    print(f"Date: {summary['date']}")
    print(f"Present: {summary['present_students']}/{summary['total_students']}")
    print(f"Attendance Rate: {summary['attendance_rate']}%")
    
    # Create Excel file
    print("\n3. Creating Excel file...")
    excel_file = manager.create_attendance_excel()
    print(f"Excel file created: {excel_file}")
    
    # Get statistics
    print("\n4. Overall statistics:")
    stats = manager.get_attendance_statistics()
    print(f"Total Sessions: {stats['total_sessions']}")
    print(f"Overall Attendance Rate: {stats['overall_attendance_rate']}%")

if __name__ == "__main__":
    main()
