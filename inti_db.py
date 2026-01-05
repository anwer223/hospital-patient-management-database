

import sys
import sqlite3
import os
from datetime import datetime, timedelta

DB_NAME = "hospital_enhanced.db"

class HospitalDatabase:
    """Database handler for the hospital system - ENHANCED VERSION"""
    
    def __init__(self):
        self.conn = None
        self.connect()
        self.create_tables()
        self.insert_sample_data()
    
    def connect(self):
        """Establish database connection"""
        self.conn = sqlite3.connect(DB_NAME, timeout=10)
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.row_factory = sqlite3.Row
    
    def create_tables(self):
        """Create all enhanced tables"""
        print("Creating enhanced database tables...")
        
        # PATIENTS table
        req1 = """
        CREATE TABLE IF NOT EXISTS patients (
            patient_id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_code TEXT UNIQUE NOT NULL,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            date_of_birth DATE NOT NULL,
            gender TEXT CHECK(gender IN ('Male', 'Female', 'Other')),
            admission_date DATE DEFAULT CURRENT_DATE,
            room_number TEXT,
            ward TEXT CHECK(ward IN ('ICU', 'General', 'Cardiology', 'Emergency', 'Pediatrics')),
            status TEXT CHECK(status IN ('Critical', 'Serious', 'Stable', 'Discharged')) DEFAULT 'Stable',
            blood_type TEXT,
            allergies TEXT,
            primary_doctor TEXT,
            notes TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """
        
        # DEVICES table
        req2 = """
        CREATE TABLE IF NOT EXISTS devices (
            device_id INTEGER PRIMARY KEY AUTOINCREMENT,
            device_code TEXT UNIQUE NOT NULL,
            device_name TEXT NOT NULL,
            device_type TEXT CHECK(device_type IN ('Monitor', 'Ventilator', 'ECG', 'Infusion Pump', 'Defibrillator')),
            manufacturer TEXT,
            model TEXT,
            serial_number TEXT,
            location TEXT NOT NULL,
            room TEXT,
            status TEXT CHECK(status IN ('Available', 'In Use', 'Maintenance', 'Calibration Due')) DEFAULT 'Available',
            current_patient_id INTEGER,
            quantity INTEGER DEFAULT 1,
            available_quantity INTEGER DEFAULT 1,
            last_calibration DATE,
            next_calibration DATE,
            warranty_until DATE,
            notes TEXT,
            FOREIGN KEY (current_patient_id) REFERENCES patients(patient_id) ON DELETE SET NULL
        )
        """
        
        # DEVICE_ASSIGNMENTS table
        req3 = """
        CREATE TABLE IF NOT EXISTS device_assignments (
            assignment_id INTEGER PRIMARY KEY AUTOINCREMENT,
            device_id INTEGER NOT NULL,
            patient_id INTEGER NOT NULL,
            assigned_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            released_at DATETIME,
            assigned_by TEXT,
            notes TEXT,
            FOREIGN KEY (device_id) REFERENCES devices(device_id) ON DELETE CASCADE,
            FOREIGN KEY (patient_id) REFERENCES patients(patient_id) ON DELETE CASCADE
        )
        """
        
        # VITAL_TYPES table
        req4 = """
        CREATE TABLE IF NOT EXISTS vital_types (
            vital_id INTEGER PRIMARY KEY,
            vital_code TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            unit TEXT NOT NULL,
            normal_min REAL,
            normal_max REAL,
            critical_min REAL,
            critical_max REAL,
            icon TEXT,
            color TEXT
        )
        """
        
        # VITAL_READINGS table
        req5 = """
        CREATE TABLE IF NOT EXISTS vital_readings (
            reading_id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL,
            vital_id INTEGER NOT NULL,
            value REAL NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            device_id INTEGER,
            is_abnormal BOOLEAN DEFAULT 0,
            severity TEXT CHECK(severity IN ('Normal', 'Warning', 'Critical')),
            note TEXT,
            FOREIGN KEY (patient_id) REFERENCES patients(patient_id) ON DELETE CASCADE,
            FOREIGN KEY (vital_id) REFERENCES vital_types(vital_id) ON DELETE CASCADE,
            FOREIGN KEY (device_id) REFERENCES devices(device_id) ON DELETE SET NULL
        )
        """
        
        # ALARMS table
        req6 = """
        CREATE TABLE IF NOT EXISTS alarms (
            alarm_id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL,
            vital_id INTEGER NOT NULL,
            value REAL NOT NULL,
            alarm_type TEXT CHECK(alarm_type IN ('Critical High', 'Critical Low', 'Warning High', 'Warning Low')),
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            acknowledged BOOLEAN DEFAULT 0,
            acknowledged_by TEXT,
            acknowledged_at DATETIME,
            resolved BOOLEAN DEFAULT 0,
            resolved_by TEXT,
            resolved_at DATETIME,
            resolution_notes TEXT,
            FOREIGN KEY (patient_id) REFERENCES patients(patient_id) ON DELETE CASCADE
        )
        """
        
        # USER_ACTIVITY table
        req7 = """
        CREATE TABLE IF NOT EXISTS user_activity (
            activity_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_action TEXT NOT NULL,
            details TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """
        
        for req in [req1, req2, req3, req4, req5, req6, req7]:
            self.conn.execute(req)
        
        self.conn.commit()
        print("✅ Enhanced tables created successfully!")
        
        # Insert vital types
        self.insert_vital_types()
    
    def insert_vital_types(self):
        """Insert vital sign types with thresholds"""
        vitals = [
            (1, 'HR', 'Heart Rate', 'bpm', 60.0, 100.0, 50.0, 120.0, '❤️', '#FF6B6B'),
            (2, 'SPO2', 'Oxygen Saturation', '%', 95.0, 100.0, 90.0, None, '🫁', '#4ECDC4'),
            (3, 'TEMP', 'Temperature', '°C', 36.0, 37.5, 35.0, 39.0, '🌡️', '#FFD166'),
            (4, 'BP_S', 'Blood Pressure (Systolic)', 'mmHg', 90.0, 120.0, 80.0, 140.0, '💓', '#06D6A0'),
            (5, 'BP_D', 'Blood Pressure (Diastolic)', 'mmHg', 60.0, 80.0, 50.0, 90.0, '💓', '#06D6A0'),
            (6, 'RR', 'Respiratory Rate', 'bpm', 12.0, 20.0, 8.0, 25.0, '💨', '#118AB2')
        ]
        
        try:
            for vital in vitals:
                self.conn.execute("""
                    INSERT OR IGNORE INTO vital_types 
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, vital)
            self.conn.commit()
            print(f"✓ Added {len(vitals)} vital types")
        except Exception as e:
            print(f"Error inserting vital types: {e}")
    
    def insert_sample_data(self):
        """Insert comprehensive sample data"""
        try:
            print("Inserting comprehensive sample data...")
            
            # Clear tables
            tables = ['user_activity', 'alarms', 'vital_readings', 'device_assignments', 
                     'devices', 'patients']
            
            for table in tables:
                try:
                    self.conn.execute(f"DELETE FROM {table}")
                except:
                    pass
            
            self.conn.commit()
            
            # Sample Patients
            patients = [
                ('P001', 'John', 'Doe', '1978-05-15', 'Male', '2024-01-10', 'ICU-2', 'ICU', 'Critical', 
                 'A+', 'Penicillin', 'Dr. Sarah Chen', 'Cardiac patient in critical condition'),
                ('P002', 'Jane', 'Smith', '1985-08-22', 'Female', '2024-01-12', 'Room-304', 'General', 'Serious',
                 'O+', 'None', 'Dr. James Wilson', 'Post-operative monitoring'),
                ('P003', 'Robert', 'Johnson', '1992-11-30', 'Male', '2024-01-15', 'Room-205', 'Cardiology', 'Stable',
                 'B-', 'Latex', 'Dr. Sarah Chen', 'Routine cardiac monitoring'),
                ('P004', 'Emily', 'Williams', '1975-03-18', 'Female', '2024-01-05', 'ER-1', 'Emergency', 'Critical',
                 'AB+', 'Peanuts', 'Dr. Michael Brown', 'Emergency admission'),
                ('P005', 'David', 'Miller', '1988-07-22', 'Male', '2024-01-18', 'Room-101', 'Pediatrics', 'Stable',
                 'A-', 'None', 'Dr. Lisa White', 'Pediatric monitoring')
            ]
            
            cursor = self.conn.cursor()
            for patient in patients:
                cursor.execute("""
                    INSERT INTO patients 
                    (patient_code, first_name, last_name, date_of_birth, gender, 
                     admission_date, room_number, ward, status, blood_type, 
                     allergies, primary_doctor, notes)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, patient)
            
            patient_ids = [cursor.lastrowid - 4 + i for i in range(5)]
            print(f"✓ Added {len(patients)} patients")
            
            # Sample Devices
            today = datetime.now().date()
            devices = [
                ('MON001', 'Philips IntelliVue MX450', 'Monitor', 'Philips', 'MX450', 'SN001', 
                 'ICU Room 2', 'ICU-2', 'Available', None, 5, 4, 
                 str(today - timedelta(days=30)), str(today + timedelta(days=60)), 
                 str(today + timedelta(days=365)), 'Primary ICU monitors'),
                ('MON002', 'GE CARESCAPE V100', 'Monitor', 'GE Healthcare', 'V100', 'SN002', 
                 'General Ward', 'WARD-1', 'In Use', patient_ids[1], 3, 2,
                 str(today - timedelta(days=45)), str(today + timedelta(days=45)),
                 str(today + timedelta(days=730)), 'Portable monitors'),
                ('VENT001', 'Hamilton C1', 'Ventilator', 'Hamilton Medical', 'C1', 'SN003',
                 'ICU Room 1', 'ICU-1', 'In Use', patient_ids[0], 2, 1,
                 str(today - timedelta(days=60)), str(today + timedelta(days=30)),
                 str(today + timedelta(days=365)), 'ICU ventilators'),
                ('ECG001', 'GE MAC 5500', 'ECG', 'GE Healthcare', 'MAC 5500', 'SN004',
                 'Cardiology', 'CARD-1', 'Available', None, 2, 2,
                 str(today - timedelta(days=15)), str(today + timedelta(days=75)),
                 str(today + timedelta(days=548)), '12-lead ECG machines'),
                ('INF001', 'Alaris Infusion Pump', 'Infusion Pump', 'BD', 'Alaris', 'SN005',
                 'ICU Room 3', 'ICU-3', 'Available', None, 8, 8,
                 str(today - timedelta(days=20)), str(today + timedelta(days=70)),
                 str(today + timedelta(days=300)), 'Infusion pumps'),
                ('DEF001', 'Philips HeartStart', 'Defibrillator', 'Philips', 'HeartStart', 'SN006',
                 'Emergency', 'ER-1', 'Maintenance', None, 3, 0,
                 str(today - timedelta(days=90)), str(today + timedelta(days=0)),
                 str(today + timedelta(days=180)), 'Defibrillators - Under maintenance')
            ]
            
            for device in devices:
                cursor.execute("""
                    INSERT INTO devices 
                    (device_code, device_name, device_type, manufacturer, model, serial_number,
                     location, room, status, current_patient_id, quantity, available_quantity,
                     last_calibration, next_calibration, warranty_until, notes)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, device)
            
            device_ids = [cursor.lastrowid - 5 + i for i in range(6)]
            print(f"✓ Added {len(devices)} devices")
            
            # Device assignments
            assignments = [
                (device_ids[1], patient_ids[1], 'System', 'Initial assignment for patient P002'),
                (device_ids[2], patient_ids[0], 'Dr. Sarah Chen', 'Critical care assignment')
            ]
            
            for assignment in assignments:
                cursor.execute("""
                    INSERT INTO device_assignments (device_id, patient_id, assigned_by, notes)
                    VALUES (?, ?, ?, ?)
                """, assignment)
            
            print("✓ Created device assignments")
            
            # Add sample vital readings
            import random
            for patient_id in patient_ids[:3]:
                for vital_id in [1, 2, 3]:
                    if vital_id == 1:
                        if patient_id == patient_ids[0]:
                            value = random.uniform(110, 130)
                        elif patient_id == patient_ids[2]:
                            value = random.uniform(55, 60)
                        else:
                            value = random.uniform(65, 85)
                    elif vital_id == 2:
                        if patient_id == patient_ids[0]:
                            value = random.uniform(88, 92)
                        else:
                            value = random.uniform(96, 99)
                    else:
                        if patient_id == patient_ids[1]:
                            value = random.uniform(38.5, 39.2)
                        else:
                            value = random.uniform(36.5, 37.2)
                    
                    cursor.execute("SELECT normal_min, normal_max, critical_min, critical_max FROM vital_types WHERE vital_id = ?", (vital_id,))
                    vital_info = cursor.fetchone()
                    
                    is_abnormal = False
                    severity = 'Normal'
                    
                    if vital_info:
                        normal_min, normal_max, critical_min, critical_max = vital_info
                        if critical_min and value < critical_min:
                            is_abnormal = True
                            severity = 'Critical'
                        elif critical_max and value > critical_max:
                            is_abnormal = True
                            severity = 'Critical'
                        elif value < normal_min or value > normal_max:
                            is_abnormal = True
                            severity = 'Warning'
                    
                    device_id = device_ids[1] if patient_id == patient_ids[1] else device_ids[0]
                    
                    cursor.execute("""
                        INSERT INTO vital_readings 
                        (patient_id, vital_id, value, device_id, is_abnormal, severity, note)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (patient_id, vital_id, round(value, 1), device_id, is_abnormal, severity, 'Sample reading'))
            
            print("✓ Added sample vital readings")
            
            # Create alarms for abnormal readings
            cursor.execute("SELECT reading_id, patient_id, vital_id, value FROM vital_readings WHERE is_abnormal = 1")
            abnormal_readings = cursor.fetchall()
            
            for reading in abnormal_readings:
                reading_id, patient_id, vital_id, value = reading
                cursor.execute("SELECT normal_min, normal_max FROM vital_types WHERE vital_id = ?", (vital_id,))
                vital_info = cursor.fetchone()
                
                if vital_info:
                    normal_min, normal_max = vital_info
                    if value > normal_max:
                        alarm_type = 'Critical High' if value > normal_max + 10 else 'Warning High'
                    else:
                        alarm_type = 'Critical Low' if value < normal_min - 10 else 'Warning Low'
                    
                    cursor.execute("""
                        INSERT INTO alarms 
                        (patient_id, vital_id, value, alarm_type)
                        VALUES (?, ?, ?, ?)
                    """, (patient_id, vital_id, value, alarm_type))
            
            print("✓ Created alarms for abnormal readings")
            
            self.conn.commit()
            print("\n✅ Comprehensive sample data inserted successfully!")
            
        except Exception as e:
            print(f"❌ Error inserting sample data: {e}")
            self.conn.rollback()
            raise
    
    # ========== PATIENT METHODS ==========
    
    def get_all_patients(self):
        """Get all patients"""
        try:
            cur = self.conn.cursor()
            cur.execute("SELECT * FROM patients ORDER BY status, admission_date DESC")
            return cur.fetchall()
        except Exception as e:
            print(f"Error getting patients: {e}")
            return []
    
    def add_patient(self, patient_code, first_name, last_name, date_of_birth, gender, room_number, ward, status='Stable'):
        """Add a new patient"""
        try:
            cur = self.conn.cursor()
            req = """
                INSERT INTO patients 
                (patient_code, first_name, last_name, date_of_birth, gender, 
                 room_number, ward, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """
            cur.execute(req, (patient_code, first_name, last_name, date_of_birth, gender, room_number, ward, status))
            self.conn.commit()
            print(f"Patient {patient_code} added successfully!")
            return True
        except Exception as e:
            print(f"Error adding patient: {e}")
            return False
    
    # ========== DEVICE METHODS ==========
    
    def get_all_devices(self):
        """Get all devices"""
        try:
            cur = self.conn.cursor()
            cur.execute("SELECT * FROM devices ORDER BY status")
            return cur.fetchall()
        except Exception as e:
            print(f"Error getting devices: {e}")
            return []
    
    def add_device(self, device_code, device_name, device_type, location):
        """Add a new device"""
        try:
            cur = self.conn.cursor()
            req = """
                INSERT INTO devices 
                (device_code, device_name, device_type, location, status)
                VALUES (?, ?, ?, ?, 'Available')
            """
            cur.execute(req, (device_code, device_name, device_type, location))
            self.conn.commit()
            print(f"Device {device_code} added successfully!")
            return True
        except Exception as e:
            print(f"Error adding device: {e}")
            return False
    
    # ========== VITAL METHODS ==========
    
    def get_vital_types(self):
        """Get all vital sign types"""
        try:
            cur = self.conn.cursor()
            cur.execute("SELECT vital_id, name, unit FROM vital_types ORDER BY vital_id")
            return cur.fetchall()
        except Exception as e:
            print(f"Error getting vital types: {e}")
            return []
    
    def add_vital_reading(self, patient_id, vital_id, value):
        """Add a vital reading"""
        try:
            cur = self.conn.cursor()
            
            # Get thresholds
            cur.execute("SELECT normal_min, normal_max, critical_min, critical_max FROM vital_types WHERE vital_id = ?", (vital_id,))
            vital = cur.fetchone()
            
            is_abnormal = False
            severity = 'Normal'
            
            if vital:
                normal_min, normal_max, critical_min, critical_max = vital
                if (critical_max and value > critical_max) or (critical_min and value < critical_min):
                    is_abnormal = True
                    severity = 'Critical'
                elif value > normal_max or value < normal_min:
                    is_abnormal = True
                    severity = 'Warning'
            
            req = """
                INSERT INTO vital_readings 
                (patient_id, vital_id, value, is_abnormal, severity)
                VALUES (?, ?, ?, ?, ?)
            """
            cur.execute(req, (patient_id, vital_id, value, is_abnormal, severity))
            self.conn.commit()
            
            if is_abnormal:
                alarm_type = 'Critical High' if value > normal_max else 'Critical Low' if value < normal_min else 'Warning'
                cur.execute("INSERT INTO alarms (patient_id, vital_id, value, alarm_type) VALUES (?, ?, ?, ?)",
                          (patient_id, vital_id, value, alarm_type))
                self.conn.commit()
                print(f"⚠️ ALARM! {severity.upper()} reading recorded!")
            else:
                print(f"Vital reading recorded successfully!")
            
            return True
        except Exception as e:
            print(f"Error adding vital reading: {e}")
            return False
    
    # ========== ALARM METHODS ==========
    
    def get_all_alarms(self):
        """Get all alarms"""
        try:
            cur = self.conn.cursor()
            cur.execute("""
                SELECT a.*, p.patient_code, vt.name as vital_name 
                FROM alarms a
                JOIN patients p ON a.patient_id = p.patient_id
                JOIN vital_types vt ON a.vital_id = vt.vital_id
                WHERE a.resolved = 0
                ORDER BY a.timestamp DESC
            """)
            return cur.fetchall()
        except Exception as e:
            print(f"Error getting alarms: {e}")
            return []
    
    def acknowledge_alarm(self, alarm_id):
        """Acknowledge an alarm"""
        try:
            cur = self.conn.cursor()
            req = "UPDATE alarms SET acknowledged = 1, acknowledged_at = CURRENT_TIMESTAMP WHERE alarm_id = ?"
            cur.execute(req, (alarm_id,))
            self.conn.commit()
            print("Alarm acknowledged!")
            return True
        except Exception as e:
            print(f"Error acknowledging alarm: {e}")
            return False
    
    # ========== STATISTICS ==========
    
    def get_statistics(self):
        """Get system statistics"""
        try:
            cur = self.conn.cursor()
            
            stats = {}
            
            # Patient stats
            cur.execute("SELECT status, COUNT(*) FROM patients GROUP BY status")
            stats['patients_by_status'] = dict(cur.fetchall())
            
            cur.execute("SELECT ward, COUNT(*) FROM patients GROUP BY ward")
            stats['patients_by_ward'] = dict(cur.fetchall())
            
            # Device stats
            cur.execute("SELECT status, COUNT(*) FROM devices GROUP BY status")
            stats['devices_by_status'] = dict(cur.fetchall())
            
            # Alarm stats
            cur.execute("SELECT COUNT(*) FROM alarms WHERE resolved = 0")
            stats['active_alarms'] = cur.fetchone()[0]
            
            return stats
            
        except Exception as e:
            print(f"Error getting statistics: {e}")
            return {}
    
    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()

# ============================================================================
# MAIN MENU AND FUNCTIONS
# ============================================================================

def clear_screen():
    """Clear the console screen"""
    os.system('clear' if os.name == 'posix' else 'cls')

def display_menu():
    """Display the main menu"""
    clear_screen()
    print("=" * 60)
    print("🏥 HOSPITAL MANAGEMENT SYSTEM - MAIN MENU")
    print("=" * 60)
    print("0: Create Database")
    print("1: Add New Patient")
    print("2: Add New Device")
    print("3: Add Vital Reading")
    print("4: View All Patients")
    print("5: View All Devices")
    print("6: View Active Alarms")
    print("7: Acknowledge Alarm")
    print("8: View Statistics")
    print("9: View All Vital Readings")
    print("-1: Exit")
    print("=" * 60)

def create_database():
    """Create the database and tables"""
    print("\nCreating database...")
    db = HospitalDatabase()
    print("✅ Database created successfully with sample data!")
    input("\nPress Enter to continue...")
    return db

def add_patient(db):
    """Add a new patient"""
    print("\n--- ADD NEW PATIENT ---")
    patient_code = input("Patient Code (e.g., P001): ")
    first_name = input("First Name: ")
    last_name = input("Last Name: ")
    date_of_birth = input("Date of Birth (YYYY-MM-DD): ")
    gender = input("Gender (Male/Female/Other): ")
    room_number = input("Room Number: ")
    ward = input("Ward (ICU/General/Cardiology/Emergency/Pediatrics): ")
    status = input("Status (Critical/Serious/Stable) [Stable]: ") or "Stable"
    
    if db.add_patient(patient_code, first_name, last_name, date_of_birth, gender, room_number, ward, status):
        input("\nPress Enter to continue...")

def add_device(db):
    """Add a new device"""
    print("\n--- ADD NEW DEVICE ---")
    device_code = input("Device Code (e.g., MON001): ")
    device_name = input("Device Name: ")
    device_type = input("Device Type (Monitor/Ventilator/ECG/Infusion Pump/Defibrillator): ")
    location = input("Location: ")
    
    if db.add_device(device_code, device_name, device_type, location):
        input("\nPress Enter to continue...")

def add_vital_reading(db):
    """Add a vital reading"""
    print("\n--- ADD VITAL READING ---")
    
    # Get patients
    patients = db.get_all_patients()
    if not patients:
        print("No patients found!")
        input("\nPress Enter to continue...")
        return
    
    print("\nAvailable Patients:")
    for patient in patients:
        print(f"{patient['patient_id']}: {patient['patient_code']} - {patient['first_name']} {patient['last_name']}")
    
    patient_id = int(input("\nSelect Patient ID: "))
    
    # Get vital types
    vital_types = db.get_vital_types()
    print("\nAvailable Vital Signs:")
    for vital in vital_types:
        print(f"{vital['vital_id']}: {vital['name']} ({vital['unit']})")
    
    vital_id = int(input("\nSelect Vital ID: "))
    value = float(input("Value: "))
    
    if db.add_vital_reading(patient_id, vital_id, value):
        input("\nPress Enter to continue...")

def view_patients(db):
    """View all patients"""
    print("\n--- ALL PATIENTS ---")
    patients = db.get_all_patients()
    
    if not patients:
        print("No patients found!")
    else:
        print("\u2550" * 80)
        print(f"{'ID':<5} {'Code':<10} {'Name':<25} {'Ward':<15} {'Room':<10} {'Status':<10}")
        print("\u2550" * 80)
        
        for patient in patients:
            name = f"{patient['first_name']} {patient['last_name']}"
            print(f"{patient['patient_id']:<5} {patient['patient_code']:<10} {name:<25} "
                  f"{patient['ward']:<15} {patient['room_number']:<10} {patient['status']:<10}")
    
    input("\nPress Enter to continue...")

def view_devices(db):
    """View all devices"""
    print("\n--- ALL DEVICES ---")
    devices = db.get_all_devices()
    
    if not devices:
        print("No devices found!")
    else:
        print("\u2550" * 80)
        print(f"{'ID':<5} {'Code':<10} {'Name':<25} {'Type':<15} {'Status':<15} {'Location':<15}")
        print("\u2550" * 80)
        
        for device in devices:
            print(f"{device['device_id']:<5} {device['device_code']:<10} {device['device_name']:<25} "
                  f"{device['device_type']:<15} {device['status']:<15} {device['location']:<15}")
    
    input("\nPress Enter to continue...")

def view_alarms(db):
    """View active alarms"""
    print("\n--- ACTIVE ALARMS ---")
    alarms = db.get_all_alarms()
    
    if not alarms:
        print("No active alarms!")
    else:
        print("\u2550" * 80)
        print(f"{'ID':<5} {'Patient':<10} {'Vital':<15} {'Value':<10} {'Type':<15} {'Time':<20}")
        print("\u2550" * 80)
        
        for alarm in alarms:
            time_str = str(alarm['timestamp'])[11:19]
            print(f"{alarm['alarm_id']:<5} {alarm['patient_code']:<10} {alarm['vital_name']:<15} "
                  f"{alarm['value']:<10} {alarm['alarm_type']:<15} {time_str:<20}")
    
    input("\nPress Enter to continue...")

def acknowledge_alarm(db):
    """Acknowledge an alarm"""
    print("\n--- ACKNOWLEDGE ALARM ---")
    alarms = db.get_all_alarms()
    
    if not alarms:
        print("No active alarms to acknowledge!")
        input("\nPress Enter to continue...")
        return
    
    print("\nActive Alarms:")
    for alarm in alarms:
        time_str = str(alarm['timestamp'])[11:19]
        print(f"{alarm['alarm_id']}: {alarm['patient_code']} - {alarm['vital_name']} = {alarm['value']} "
              f"({alarm['alarm_type']}) at {time_str}")
    
    alarm_id = int(input("\nEnter Alarm ID to acknowledge: "))
    
    if db.acknowledge_alarm(alarm_id):
        input("\nPress Enter to continue...")

def view_statistics(db):
    """View system statistics"""
    print("\n--- SYSTEM STATISTICS ---")
    stats = db.get_statistics()
    
    print("\n📊 PATIENT STATISTICS")
    print("\u2550" * 40)
    if 'patients_by_status' in stats:
        for status, count in stats['patients_by_status'].items():
            print(f"{status}: {count}")
    
    print("\n\n💻 DEVICE STATISTICS")
    print("\u2550" * 40)
    if 'devices_by_status' in stats:
        for status, count in stats['devices_by_status'].items():
            print(f"{status}: {count}")
    
    print("\n\n🚨 ALARM STATISTICS")
    print("\u2550" * 40)
    print(f"Active Alarms: {stats.get('active_alarms', 0)}")
    
    input("\n\nPress Enter to continue...")

def view_vital_readings(db):
    """View all vital readings"""
    print("\n--- VITAL READINGS ---")
    try:
        cur = db.conn.cursor()
        cur.execute("""
            SELECT vr.reading_id, p.patient_code, vt.name, vr.value, vt.unit, 
                   vr.severity, vr.timestamp
            FROM vital_readings vr
            JOIN patients p ON vr.patient_id = p.patient_id
            JOIN vital_types vt ON vr.vital_id = vt.vital_id
            ORDER BY vr.timestamp DESC
            LIMIT 20
        """)
        readings = cur.fetchall()
        
        if not readings:
            print("No vital readings found!")
        else:
            print("\u2550" * 80)
            print(f"{'Time':<10} {'Patient':<10} {'Vital':<15} {'Value':<10} {'Unit':<8} {'Status':<10}")
            print("\u2550" * 80)
            
            for reading in readings:
                time_str = str(reading['timestamp'])[11:19]
                print(f"{time_str:<10} {reading['patient_code']:<10} {reading['name']:<15} "
                      f"{reading['value']:<10} {reading['unit']:<8} {reading['severity']:<10}")
    
    except Exception as e:
        print(f"Error viewing vital readings: {e}")
    
    input("\nPress Enter to continue...")

# ============================================================================
# MAIN PROGRAM
# ============================================================================

def main():
    """Main program loop"""
    db = None
    choice = 0
    
    print("=" * 60)
    print("🏥 HOSPITAL MANAGEMENT SYSTEM")
    print("Enhanced Version with Device Management")
    print("=" * 60)
    
    input("\nPress Enter to start the system...")
    
    while choice != -1:
        display_menu()
        
        try:
            choice = int(input("\nEnter your choice: "))
        except ValueError:
            print("Invalid input! Please enter a number.")
            input("\nPress Enter to continue...")
            continue
        
        if choice == 0:
            db = create_database()
        elif choice == 1:
            if db:
                add_patient(db)
            else:
                print("Please create the database first (Option 0)!")
                input("\nPress Enter to continue...")
        elif choice == 2:
            if db:
                add_device(db)
            else:
                print("Please create the database first (Option 0)!")
                input("\nPress Enter to continue...")
        elif choice == 3:
            if db:
                add_vital_reading(db)
            else:
                print("Please create the database first (Option 0)!")
                input("\nPress Enter to continue...")
        elif choice == 4:
            if db:
                view_patients(db)
            else:
                print("Please create the database first (Option 0)!")
                input("\nPress Enter to continue...")
        elif choice == 5:
            if db:
                view_devices(db)
            else:
                print("Please create the database first (Option 0)!")
                input("\nPress Enter to continue...")
        elif choice == 6:
            if db:
                view_alarms(db)
            else:
                print("Please create the database first (Option 0)!")
                input("\nPress Enter to continue...")
        elif choice == 7:
            if db:
                acknowledge_alarm(db)
            else:
                print("Please create the database first (Option 0)!")
                input("\nPress Enter to continue...")
        elif choice == 8:
            if db:
                view_statistics(db)
            else:
                print("Please create the database first (Option 0)!")
                input("\nPress Enter to continue...")
        elif choice == 9:
            if db:
                view_vital_readings(db)
            else:
                print("Please create the database first (Option 0)!")
                input("\nPress Enter to continue...")
        elif choice == -1:
            print("\nThank you for using Hospital Management System!")
            if db:
                db.close()
        else:
            print("Invalid choice! Please try again.")
            input("\nPress Enter to continue...")

if __name__ == "__main__":
    main()