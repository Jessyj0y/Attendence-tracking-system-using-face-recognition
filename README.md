# Vision Role - AI Attendance Tracking System

A complete, production-ready face recognition attendance system with continuous monitoring, real-time dashboard, and automated attendance tracking.

## 🚀 Features

- **Real-time Face Recognition**: Advanced LBPH-based face detection and recognition
- **Continuous Monitoring**: CCTV-style monitoring with live camera feed
- **Automatic Attendance**: Mark attendance automatically with confidence scoring
- **Web Dashboard**: Real-time Flask dashboard with attendance statistics
- **Excel Export**: Automated attendance reports in Excel format
- **Anti-Proxy System**: Prevents duplicate attendance marking
- **Admin Panel**: Student management and system configuration
- **Live Statistics**: Real-time attendance rates and classroom strength

## 📋 System Requirements

- Python 3.8 or higher
- Webcam/Camera
- 4GB+ RAM recommended
- Windows/Linux/macOS

## 🛠️ Installation

### 1. Clone/Download the Project
```bash
cd C:\Users\jessy\CascadeProjects\VisionRole
```

### 2. Create Virtual Environment
```bash
python -m venv venv
venv\Scripts\activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Verify Installation
```bash
python -c "import cv2; print('OpenCV version:', cv2.__version__)"
```

## 🎯 Quick Start Guide

### Step 1: Add Students and Collect Dataset
```bash
python dataset.py
```
- Choose option 1 to add new students
- Choose option 2 to collect face images
- Capture 30 images per student for best results

### Step 2: Train Face Recognition Model
```bash
python train.py
```
- This trains the LBPH face recognizer
- Model will be saved in `models/` directory

### Step 3: Start Face Recognition Monitoring
```bash
python recognize.py
```
- Opens real-time camera feed
- Automatically marks attendance
- Press 'q' to quit, 'r' to reset session

### Step 4: Launch Web Dashboard
```bash
python dashboard.py
```
- Open browser to `http://localhost:5000`
- Login with:
  - Username: `admin`, Password: `admin123`
  - Username: `teacher`, Password: `teacher123`

## 📁 Project Structure

```
VisionRole/
├── dataset.py              # Student registration and dataset collection
├── train.py                # Face recognition model training
├── recognize.py            # Real-time face recognition and attendance
├── attendance.py           # Attendance logging and Excel export
├── dashboard.py            # Flask web dashboard
├── whatsapp.py             # WhatsApp notifications (optional)
├── main.py                 # Main application entry point
├── requirements.txt        # Python dependencies
├── students.json           # Student database
├── dataset/                # Student face images
│   ├── StudentName_ID/
│   │   ├── StudentName_1.jpg
│   │   ├── StudentName_2.jpg
│   │   └── ...
├── models/                 # Trained models
│   ├── face_trainer.yml
│   ├── labels.pickle
│   └── students_updated.json
├── attendance_data/        # Attendance records
│   ├── attendance_YYYY-MM-DD.xlsx
│   └── attendance_log.json
├── templates/              # HTML templates
│   ├── login.html
│   ├── dashboard.html
│   └── admin.html
└── static/                 # Static files
    ├── css/
    ├── js/
    └── images/
```

## 🎮 Detailed Usage Instructions

### 1. Dataset Collection

```bash
python dataset.py
```

**Options:**
1. **Add New Student**: Enter student name and ID
2. **Collect Dataset**: Capture face images for existing students
3. **List Students**: View all registered students
4. **Delete Student**: Remove student and their data

**Tips for Good Dataset:**
- Ensure good lighting
- Capture different angles
- Remove glasses if possible
- Keep face centered in the frame
- Capture 30+ images per student

### 2. Model Training

```bash
python train.py
```

**Training Process:**
- Loads all student images from `dataset/`
- Trains LBPH face recognizer
- Validates model accuracy
- Saves trained model to `models/`

**Expected Accuracy:** 70-90% with good dataset

### 3. Real-Time Attendance

```bash
python recognize.py
```

**Controls:**
- **'q'**: Quit monitoring
- **'r'**: Reset current session
- **'s'**: Show current attendance summary

**Features:**
- Live camera feed with face detection
- Confidence threshold (70% default)
- Automatic attendance marking
- Real-time statistics display

### 4. Web Dashboard

```bash
python dashboard.py
```

**Dashboard Features:**
- Real-time attendance statistics
- Live monitoring control
- Attendance charts and graphs
- Student management
- Excel export functionality

**Access URLs:**
- Dashboard: `http://localhost:5000`
- Admin Panel: `http://localhost:5000/admin`

## 🔧 Configuration

### Camera Settings
Edit `recognize.py` to adjust camera resolution:
```python
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
```

### Confidence Threshold
Adjust in `recognize.py`:
```python
recognizer = FaceRecognizer(confidence_threshold=70)
```

### Port Configuration
Change Flask port in `dashboard.py`:
```python
app.run(debug=True, host='0.0.0.0', port=5000)
```

## 📊 Excel Reports

Attendance reports are automatically generated in:
```
attendance_data/attendance_YYYY-MM-DD.xlsx
```

**Report Features:**
- Color-coded attendance status
- Student details and timestamps
- Confidence scores
- Summary statistics

## 🚨 Troubleshooting

### Common Issues

**1. Camera Not Found**
```bash
# Check camera devices
python -c "import cv2; print('Cameras:', cv2.VideoCapture(0).isOpened())"
```

**2. Model Training Fails**
- Ensure dataset has at least 2 students
- Check image quality in dataset folder
- Verify OpenCV installation

**3. Low Recognition Accuracy**
- Increase dataset images (30+ per student)
- Improve lighting conditions
- Ensure face is clearly visible
- Retrain model with better data

**4. Dashboard Not Loading**
- Check Flask installation: `pip install flask`
- Verify port 5000 is not in use
- Check browser console for errors

### Error Messages

**"No face detected!"**
- Position face properly in camera
- Ensure good lighting
- Remove obstructions (glasses, masks)

**"Trained model not found!"**
- Run `python train.py` first
- Check `models/` directory exists

**"Students database file not found!"**
- Run `python dataset.py` to add students
- Check `students.json` exists

## 🔐 Security Features

- **Anti-Proxy System**: Only one attendance mark per session
- **Confidence Threshold**: Prevents false positive matches
- **Session Management**: Secure login system
- **Data Validation**: Input sanitization and error handling

## 📈 Performance Optimization

- **Hardware Acceleration**: Use GPU for faster training (optional)
- **Camera Resolution**: Adjust based on system performance
- **Batch Processing**: Process multiple faces simultaneously
- **Memory Management**: Efficient data handling for large datasets

## 🔄 Advanced Features

### WhatsApp Notifications (Optional)
```bash
python whatsapp.py
```
- Requires Selenium and WhatsApp Web
- Sends attendance summaries to HOD
- Configurable message templates

### Multi-Classroom Support
- Create separate dataset folders per classroom
- Train separate models per classroom
- Use different camera inputs

### Cloud Database Integration
- Replace JSON files with MySQL/Firebase
- Enable multi-location access
- Real-time synchronization

## 📞 Support

For issues and questions:
1. Check this README first
2. Verify all dependencies are installed
3. Check error logs in console
4. Ensure camera permissions are granted

## 📝 License

This project is for educational and demonstration purposes. Use responsibly and comply with privacy regulations.

---

**Vision Role - Transforming Attendance with AI** 🎓✨
