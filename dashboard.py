"""
Vision Role - AI Attendance Tracking System
Flask Dashboard Module
Web dashboard with real-time monitoring and attendance visualization
"""

from flask import Flask, render_template, jsonify, request, redirect, url_for, flash, session
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
import json
import os
from datetime import datetime, timedelta
import plotly.graph_objs as go
import plotly.utils
import threading
import time
import logging
from attendance import AttendanceManager
from recognize import FaceRecognizer

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.secret_key = 'vision_role_secret_key_2024'

# Flask-Login setup
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# User class for authentication
class User(UserMixin):
    def __init__(self, id, username, password):
        self.id = id
        self.username = username
        self.password = password

# Mock user database (in production, use a real database)
users = {
    'admin': User('1', 'admin', 'admin123'),
    'teacher': User('2', 'teacher', 'teacher123')
}

@login_manager.user_loader
def load_user(user_id):
    for user in users.values():
        if user.id == user_id:
            return user
    return None

# Global variables
attendance_manager = AttendanceManager()
face_recognizer = None
monitoring_active = False
monitoring_thread = None

# Dashboard data store
dashboard_data = {
    'current_session': {
        'active': False,
        'start_time': None,
        'present_students': [],
        'total_students': 0,
        'attendance_rate': 0
    },
    'last_update': datetime.now().isoformat()
}

@app.route('/')
@login_required
def index():
    """Main dashboard page"""
    return render_template('dashboard.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login page"""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = users.get(username)
        if user and user.password == password:
            login_user(user)
            flash('Login successful!', 'success')
            return redirect(url_for('index'))
        else:
            flash('Invalid username or password', 'error')
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    """Logout"""
    logout_user()
    flash('You have been logged out', 'info')
    return redirect(url_for('login'))

@app.route('/api/dashboard/stats')
@login_required
def get_dashboard_stats():
    """Get dashboard statistics"""
    try:
        # Get today's attendance summary
        today = datetime.now().strftime('%Y-%m-%d')
        summary = attendance_manager.get_attendance_summary(today)
        
        # Get weekly attendance
        weekly_data = attendance_manager.get_weekly_attendance()
        
        # Get overall statistics
        overall_stats = attendance_manager.get_attendance_statistics()
        
        return jsonify({
            'today': summary,
            'weekly': weekly_data,
            'overall': overall_stats,
            'current_session': dashboard_data['current_session'],
            'last_update': dashboard_data['last_update']
        })
    except Exception as e:
        logger.error(f"Error getting dashboard stats: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/attendance/today')
@login_required
def get_today_attendance():
    """Get today's attendance details"""
    try:
        today = datetime.now().strftime('%Y-%m-%d')
        summary = attendance_manager.get_attendance_summary(today)
        return jsonify(summary)
    except Exception as e:
        logger.error(f"Error getting today's attendance: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/attendance/weekly')
@login_required
def get_weekly_attendance():
    """Get weekly attendance data"""
    try:
        weekly_data = attendance_manager.get_weekly_attendance()
        return jsonify(weekly_data)
    except Exception as e:
        logger.error(f"Error getting weekly attendance: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/attendance/student/<student_id>')
@login_required
def get_student_attendance(student_id):
    """Get attendance history for a specific student"""
    try:
        history = attendance_manager.get_student_attendance_history(student_id)
        return jsonify(history)
    except Exception as e:
        logger.error(f"Error getting student attendance: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/attendance/export')
@login_required
def export_attendance():
    """Export attendance data"""
    try:
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        if not start_date or not end_date:
            return jsonify({'error': 'Start date and end date are required'}), 400
        
        output_file = attendance_manager.export_attendance_report(start_date, end_date)
        return jsonify({'message': 'Export completed', 'file': output_file})
    except Exception as e:
        logger.error(f"Error exporting attendance: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/monitoring/start')
@login_required
def start_monitoring():
    """Start face recognition monitoring"""
    global monitoring_active, monitoring_thread, face_recognizer
    
    try:
        if monitoring_active:
            return jsonify({'message': 'Monitoring is already active'})
        
        # Initialize face recognizer
        face_recognizer = FaceRecognizer()
        
        # Start monitoring in background thread
        monitoring_active = True
        monitoring_thread = threading.Thread(target=monitoring_loop, daemon=True)
        monitoring_thread.start()
        
        # Update dashboard data
        dashboard_data['current_session']['active'] = True
        dashboard_data['current_session']['start_time'] = datetime.now().isoformat()
        dashboard_data['last_update'] = datetime.now().isoformat()
        
        return jsonify({'message': 'Monitoring started successfully'})
    except Exception as e:
        logger.error(f"Error starting monitoring: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/monitoring/stop')
@login_required
def stop_monitoring():
    """Stop face recognition monitoring"""
    global monitoring_active
    
    try:
        monitoring_active = False
        
        # Update dashboard data
        dashboard_data['current_session']['active'] = False
        dashboard_data['last_update'] = datetime.now().isoformat()
        
        return jsonify({'message': 'Monitoring stopped'})
    except Exception as e:
        logger.error(f"Error stopping monitoring: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/monitoring/status')
@login_required
def get_monitoring_status():
    """Get current monitoring status"""
    return jsonify({
        'active': monitoring_active,
        'session': dashboard_data['current_session'],
        'last_update': dashboard_data['last_update']
    })

def monitoring_loop():
    """Background monitoring loop"""
    global monitoring_active, face_recognizer
    
    if not face_recognizer:
        logger.error("Face recognizer not initialized")
        return
    
    # Simulate monitoring (in real implementation, this would use camera)
    while monitoring_active:
        try:
            # Simulate face detection and recognition
            # In real implementation, this would capture from camera
            
            # Update dashboard data periodically
            dashboard_data['last_update'] = datetime.now().isoformat()
            
            # Simulate some attendance data
            if face_recognizer and len(face_recognizer.attendance_marked) > 0:
                dashboard_data['current_session']['present_students'] = list(face_recognizer.attendance_marked)
                dashboard_data['current_session']['attendance_rate'] = (
                    len(face_recognizer.attendance_marked) / len(face_recognizer.students_data) * 100
                )
            
            time.sleep(5)  # Update every 5 seconds
            
        except Exception as e:
            logger.error(f"Error in monitoring loop: {str(e)}")
            time.sleep(1)

@app.route('/api/students')
@login_required
def get_students():
    """Get all students"""
    try:
        return jsonify(attendance_manager.students_data)
    except Exception as e:
        logger.error(f"Error getting students: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/students/add', methods=['POST'])
@login_required
def add_student():
    """Add a new student"""
    try:
        data = request.get_json()
        name = data.get('name')
        student_id = data.get('id')
        
        if not name or not student_id:
            return jsonify({'error': 'Name and ID are required'}), 400
        
        # Add to students data (in real implementation, this would update the database)
        attendance_manager.students_data[student_id] = {
            'name': name,
            'id': student_id,
            'created_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        return jsonify({'message': 'Student added successfully'})
    except Exception as e:
        logger.error(f"Error adding student: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/charts/attendance-chart')
@login_required
def attendance_chart():
    """Generate attendance chart using Plotly"""
    try:
        weekly_data = attendance_manager.get_weekly_attendance()
        
        dates = [item['date'] for item in weekly_data]
        present_counts = [item['present_students'] for item in weekly_data]
        absent_counts = [item['absent_students'] for item in weekly_data]
        
        fig = go.Figure()
        
        fig.add_trace(go.Bar(
            x=dates,
            y=present_counts,
            name='Present',
            marker_color='green'
        ))
        
        fig.add_trace(go.Bar(
            x=dates,
            y=absent_counts,
            name='Absent',
            marker_color='red'
        ))
        
        fig.update_layout(
            title='Weekly Attendance Overview',
            xaxis_title='Date',
            yaxis_title='Number of Students',
            barmode='stack',
            template='plotly_white'
        )
        
        return jsonify(json.loads(fig.to_json()))
    except Exception as e:
        logger.error(f"Error generating attendance chart: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/charts/attendance-rate')
@login_required
def attendance_rate_chart():
    """Generate attendance rate chart"""
    try:
        weekly_data = attendance_manager.get_weekly_attendance()
        
        dates = [item['date'] for item in weekly_data]
        rates = [item['attendance_rate'] for item in weekly_data]
        
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            x=dates,
            y=rates,
            mode='lines+markers',
            name='Attendance Rate (%)',
            line=dict(color='blue', width=3),
            marker=dict(size=8)
        ))
        
        fig.update_layout(
            title='Weekly Attendance Rate',
            xaxis_title='Date',
            yaxis_title='Attendance Rate (%)',
            template='plotly_white',
            yaxis=dict(range=[0, 100])
        )
        
        return jsonify(json.loads(fig.to_json()))
    except Exception as e:
        logger.error(f"Error generating attendance rate chart: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/admin')
@login_required
def admin_panel():
    """Admin panel"""
    return render_template('admin.html')

@app.route('/api/system/status')
@login_required
def system_status():
    """Get system status"""
    try:
        # Check if model files exist
        model_exists = os.path.exists('models/face_trainer.yml')
        labels_exists = os.path.exists('models/labels.pickle')
        
        # Get training statistics
        stats = attendance_manager.get_attendance_statistics()
        
        return jsonify({
            'model_trained': model_exists and labels_exists,
            'total_students': len(attendance_manager.students_data),
            'monitoring_active': monitoring_active,
            'system_stats': stats
        })
    except Exception as e:
        logger.error(f"Error getting system status: {str(e)}")
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    # Create templates directory if it doesn't exist
    os.makedirs('templates', exist_ok=True)
    
    # Create static directories
    os.makedirs('static/css', exist_ok=True)
    os.makedirs('static/js', exist_ok=True)
    
    print("=== Vision Role - Dashboard System ===")
    print("Starting Flask dashboard...")
    print("Access the dashboard at: http://localhost:5000")
    print("Login credentials:")
    print("  Username: admin, Password: admin123")
    print("  Username: teacher, Password: teacher123")
    print()
    
    app.run(debug=True, host='0.0.0.0', port=5000)
