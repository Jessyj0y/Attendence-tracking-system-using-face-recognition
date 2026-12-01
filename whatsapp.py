"""
Vision Role - AI Attendance Tracking System
WhatsApp Notification Module
Automatically sends attendance summaries via WhatsApp Web
"""

import time
import json
import os
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
import logging
from attendance import AttendanceManager

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class WhatsAppNotifier:
    def __init__(self):
        self.driver = None
        self.attendance_manager = AttendanceManager()
        self.config_file = "whatsapp_config.json"
        self.load_config()
        
    def load_config(self):
        """Load WhatsApp configuration"""
        try:
            with open(self.config_file, 'r') as f:
                self.config = json.load(f)
        except FileNotFoundError:
            # Create default config
            self.config = {
                "hod_name": "HOD",
                "hod_phone": "",
                "message_template": "Vision Role Attendance Report\n\nDate: {date}\nTotal Students: {total}\nPresent: {present}\nAbsent: {absent}\nAttendance Rate: {rate}%\n\nPresent Students:\n{present_list}\n\nAbsent Students:\n{absent_list}",
                "auto_send": False,
                "send_time": "17:00"  # 5:00 PM
            }
            self.save_config()
    
    def save_config(self):
        """Save WhatsApp configuration"""
        with open(self.config_file, 'w') as f:
            json.dump(self.config, f, indent=4)
    
    def setup_driver(self):
        """Setup Chrome WebDriver"""
        try:
            chrome_options = Options()
            chrome_options.add_argument("--disable-notifications")
            chrome_options.add_argument("--disable-infobars")
            chrome_options.add_argument("--start-maximized")
            
            # Uncomment below for headless mode
            # chrome_options.add_argument("--headless")
            
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            
            logger.info("Chrome WebDriver setup successful")
            return True
            
        except Exception as e:
            logger.error(f"Error setting up WebDriver: {str(e)}")
            return False
    
    def login_whatsapp(self):
        """Login to WhatsApp Web"""
        if not self.driver:
            if not self.setup_driver():
                return False
        
        try:
            self.driver.get("https://web.whatsapp.com")
            
            print("Please scan the QR code to login to WhatsApp Web")
            print("Waiting for login...")
            
            # Wait for login to complete (check for search box)
            WebDriverWait(self.driver, 60).until(
                EC.presence_of_element_located((By.XPATH, '//div[@contenteditable="true"][@data-tab="3"]'))
            )
            
            logger.info("WhatsApp Web login successful")
            return True
            
        except Exception as e:
            logger.error(f"Error during WhatsApp login: {str(e)}")
            return False
    
    def send_message(self, phone_number, message):
        """Send message via WhatsApp Web"""
        try:
            # Open chat with the phone number
            url = f"https://web.whatsapp.com/send?phone={phone_number}&text={message}"
            self.driver.get(url)
            
            # Wait for the chat to load
            WebDriverWait(self.driver, 20).until(
                EC.presence_of_element_located((By.XPATH, '//div[@contenteditable="true"][@data-tab="10"]'))
            )
            
            # Find and click send button
            send_button = WebDriverWait(self.driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, '//button[@class="_4Kz_- _1o7cM"]'))
            )
            send_button.click()
            
            # Wait for message to be sent
            time.sleep(3)
            
            logger.info(f"Message sent to {phone_number}")
            return True
            
        except Exception as e:
            logger.error(f"Error sending message: {str(e)}")
            return False
    
    def format_attendance_message(self, summary):
        """Format attendance summary as WhatsApp message"""
        date = summary['date']
        total = summary['total_students']
        present = summary['present_students']
        absent = summary['absent_students']
        rate = summary['attendance_rate']
        
        # Format present students list
        present_list = ""
        if summary['present_students_list']:
            for i, student in enumerate(summary['present_students_list'][:10], 1):  # Limit to 10 students
                present_list += f"{i}. {student['name']} ({student['id']}) at {student['time']}\n"
            if len(summary['present_students_list']) > 10:
                present_list += f"... and {len(summary['present_students_list']) - 10} more"
        
        # Format absent students list
        absent_list = ""
        if summary['absent_students_list']:
            for i, student in enumerate(summary['absent_students_list'][:10], 1):  # Limit to 10 students
                absent_list += f"{i}. {student['name']} ({student['id']})\n"
            if len(summary['absent_students_list']) > 10:
                absent_list += f"... and {len(summary['absent_students_list']) - 10} more"
        
        # Create message using template
        message = self.config['message_template'].format(
            date=date,
            total=total,
            present=present,
            absent=absent,
            rate=rate,
            present_list=present_list,
            absent_list=absent_list
        )
        
        return message
    
    def send_attendance_report(self, date=None):
        """Send attendance report via WhatsApp"""
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')
        
        # Get attendance summary
        summary = self.attendance_manager.get_attendance_summary(date)
        
        # Format message
        message = self.format_attendance_message(summary)
        
        # Check HOD phone number
        if not self.config['hod_phone']:
            logger.error("HOD phone number not configured")
            return False
        
        # Login to WhatsApp
        if not self.login_whatsapp():
            return False
        
        # Send message
        success = self.send_message(self.config['hod_phone'], message)
        
        if success:
            logger.info(f"Attendance report sent to {self.config['hod_name']}")
        
        return success
    
    def configure_settings(self):
        """Configure WhatsApp settings"""
        print("=== WhatsApp Notification Configuration ===")
        
        # Update HOD name
        hod_name = input(f"HOD Name [{self.config['hod_name']}: ").strip()
        if hod_name:
            self.config['hod_name'] = hod_name
        
        # Update HOD phone number
        hod_phone = input(f"HOD Phone Number [{self.config['hod_phone']}: ").strip()
        if hod_phone:
            self.config['hod_phone'] = hod_phone
        
        # Update auto-send setting
        auto_send = input(f"Auto-send reports (y/n) [{self.config['auto_send']}: ").strip().lower()
        if auto_send in ['y', 'n']:
            self.config['auto_send'] = auto_send == 'y'
        
        # Update send time
        send_time = input(f"Send time (HH:MM) [{self.config['send_time']}: ").strip()
        if send_time:
            self.config['send_time'] = send_time
        
        # Save configuration
        self.save_config()
        print("Configuration saved!")
    
    def test_connection(self):
        """Test WhatsApp connection"""
        print("Testing WhatsApp connection...")
        
        if not self.login_whatsapp():
            print("❌ WhatsApp login failed")
            return False
        
        print("✅ WhatsApp login successful")
        
        if not self.config['hod_phone']:
            print("⚠️  HOD phone number not configured")
            return False
        
        print("✅ Configuration complete")
        return True
    
    def auto_send_scheduler(self):
        """Scheduler for automatic sending"""
        while True:
            try:
                current_time = datetime.now().strftime('%H:%M')
                
                if current_time == self.config['send_time']:
                    logger.info("Auto-sending attendance report...")
                    self.send_attendance_report()
                    time.sleep(60)  # Wait 1 minute to avoid multiple sends
                
                time.sleep(30)  # Check every 30 seconds
                
            except Exception as e:
                logger.error(f"Error in scheduler: {str(e)}")
                time.sleep(60)
    
    def run_auto_mode(self):
        """Run in automatic mode"""
        if not self.config['auto_send']:
            print("Auto-send is disabled. Enable it in configuration.")
            return
        
        if not self.config['hod_phone']:
            print("HOD phone number not configured. Please configure first.")
            return
        
        print(f"Starting auto-sender (sends at {self.config['send_time']})...")
        print("Press Ctrl+C to stop")
        
        try:
            self.auto_send_scheduler()
        except KeyboardInterrupt:
            print("\nAuto-sender stopped")
    
    def interactive_mode(self):
        """Interactive command-line interface"""
        print("=== Vision Role - WhatsApp Notification System ===")
        print("1. Configure settings")
        print("2. Test connection")
        print("3. Send today's report")
        print("4. Send custom date report")
        print("5. Run auto-sender")
        print("6. Exit")
        
        while True:
            choice = input("\nEnter your choice (1-6): ").strip()
            
            if choice == '1':
                self.configure_settings()
                
            elif choice == '2':
                self.test_connection()
                
            elif choice == '3':
                success = self.send_attendance_report()
                if success:
                    print("✅ Today's report sent successfully!")
                else:
                    print("❌ Failed to send report")
                
            elif choice == '4':
                date = input("Enter date (YYYY-MM-DD): ").strip()
                if date:
                    success = self.send_attendance_report(date)
                    if success:
                        print(f"✅ Report for {date} sent successfully!")
                    else:
                        print("❌ Failed to send report")
                else:
                    print("Invalid date format")
                
            elif choice == '5':
                self.run_auto_mode()
                
            elif choice == '6':
                print("Exiting...")
                break
                
            else:
                print("Invalid choice! Please try again.")
        
        # Clean up
        if self.driver:
            self.driver.quit()

def main():
    """Main function"""
    notifier = WhatsAppNotifier()
    notifier.interactive_mode()

if __name__ == "__main__":
    main()
