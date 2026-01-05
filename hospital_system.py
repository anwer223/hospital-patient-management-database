#!/usr/bin/env python3

import sys
import sqlite3
import os
from datetime import datetime, timedelta
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTabWidget, QTableWidget, QTableWidgetItem, QPushButton,
    QLineEdit, QComboBox, QLabel, QMessageBox, QGroupBox,
    QFormLayout, QDateEdit, QHeaderView, QTextEdit,
    QCheckBox
)
from PyQt6.QtGui import QFont, QColor, QBrush, QPalette, QIntValidator, QDoubleValidator
from PyQt6.QtCore import Qt, QDate, QDateTime, QTimer, QRegularExpression
from PyQt6.QtGui import QRegularExpressionValidator

DB_NAME = "hospital_enhanced.db"

class HospitalDatabase:
    
    def __init__(self):
        self.conn = None
        self.connect()
        self.create_tables()
        self.insert_sample_data()
    
    def connect(self):
        self.conn = sqlite3.connect(DB_NAME, timeout=10)
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.row_factory = sqlite3.Row
    
    def create_tables(self):
        tables = [
            """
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
            """,
            
            """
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
            """,
            
            """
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
            """,
            
            """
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
            """,
            
            """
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
            """,
            
            """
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
            """,
            
            """
            CREATE TABLE IF NOT EXISTS user_activity (
                activity_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_action TEXT NOT NULL,
                details TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
            """
        ]
        
        print("Creating enhanced database tables...")
        for table_sql in tables:
            try:
                self.conn.execute(table_sql)
            except Exception as e:
                print(f"Error creating table: {e}")
        
        self.conn.commit()
        print("✅ Enhanced tables created successfully!")
        
        self.insert_vital_types()
    
    def insert_vital_types(self):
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
                    (vital_id, vital_code, name, unit, normal_min, normal_max, critical_min, critical_max, icon, color)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, vital)
            self.conn.commit()
            print(f"✓ Added {len(vitals)} vital types")
        except Exception as e:
            print(f"Error inserting vital types: {e}")
    
    def insert_sample_data(self):
        try:
            print("Inserting comprehensive sample data...")
            
            tables = ['user_activity', 'alarms', 'vital_readings', 'device_assignments', 
                     'devices', 'patients']
            
            for table in tables:
                try:
                    self.conn.execute(f"DELETE FROM {table}")
                except:
                    pass
            
            self.conn.commit()
            
            patients = [
                ('P001', 'saadi', 'rachid', '1978-05-15', 'Male', '2024-01-10', 'ICU-2', 'ICU', 'Critical', 
                 'A+', 'Penicillin', 'Dr. Sarah Chen', 'Cardiac patient in critical condition'),
                ('P002', 'anwer', 'tobbeche', '1985-08-22', 'Female', '2024-01-12', 'Room-304', 'General', 'Serious',
                 'O+', 'None', 'Dr. James Wilson', 'Post-operative monitoring'),
                ('P003', 'yacine', 'touhami', '1992-11-30', 'Male', '2024-01-15', 'Room-205', 'Cardiology', 'Stable',
                 'B-', 'Latex', 'Dr. Sarah Chen', 'Routine cardiac monitoring'),
                ('P004', 'mouh', 'louh', '1975-03-18', 'Female', '2024-01-05', 'ER-1', 'Emergency', 'Critical',
                 'AB+', 'Peanuts', 'Dr. Michael Brown', 'Emergency admission'),
                ('P005', 'lotfi', 'bdd', '1988-07-22', 'Male', '2024-01-18', 'Room-101', 'Pediatrics', 'Stable',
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
    
    def get_all_patients(self):
        try:
            cur = self.conn.cursor()
            cur.execute("""
                SELECT p.*, 
                       d.device_code as current_device,
                       d.device_name as device_name
                FROM patients p
                LEFT JOIN devices d ON p.patient_id = d.current_patient_id
                ORDER BY 
                    CASE p.status 
                        WHEN 'Critical' THEN 1
                        WHEN 'Serious' THEN 2
                        WHEN 'Stable' THEN 3
                        ELSE 4
                    END,
                    p.admission_date DESC
            """)
            return cur.fetchall()
        except Exception as e:
            print(f"Error getting patients: {e}")
            return []
    
    def add_patient(self, patient_data):
        try:
            cur = self.conn.cursor()
            
            if not patient_data.get('patient_code'):
                cur.execute("SELECT MAX(patient_id) FROM patients")
                max_id = cur.fetchone()[0] or 0
                patient_code = f"P{max_id + 1:03d}"
            else:
                patient_code = patient_data['patient_code']
            
            cur.execute("""
                INSERT INTO patients 
                (patient_code, first_name, last_name, date_of_birth, gender, 
                 admission_date, room_number, ward, status, blood_type, 
                 allergies, primary_doctor, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                patient_code,
                patient_data['first_name'],
                patient_data['last_name'],
                patient_data['dob'],
                patient_data['gender'],
                patient_data.get('admission_date', datetime.now().strftime('%Y-%m-%d')),
                patient_data['room_number'],
                patient_data['ward'],
                patient_data.get('status', 'Stable'),
                patient_data.get('blood_type', 'Unknown'),
                patient_data.get('allergies', 'None'),
                patient_data.get('primary_doctor', ''),
                patient_data.get('notes', '')
            ))
            
            patient_id = cur.lastrowid
            
            if patient_data.get('assign_device') and patient_data['ward'] == 'ICU':
                cur.execute("""
                    SELECT device_id FROM devices 
                    WHERE device_type = 'Monitor' 
                    AND status = 'Available' 
                    AND available_quantity > 0
                    LIMIT 1
                """)
                device = cur.fetchone()
                if device:
                    self.assign_device(device['device_id'], patient_id)
            
            self.log_activity(f"Added patient {patient_code}", 
                             f"Patient: {patient_data['first_name']} {patient_data['last_name']}")
            
            self.conn.commit()
            return True, f"Patient {patient_code} added successfully!"
            
        except sqlite3.IntegrityError:
            return False, "Patient code already exists!"
        except Exception as e:
            return False, f"Error: {str(e)}"
    
    def get_all_devices(self):
        try:
            cur = self.conn.cursor()
            cur.execute("""
                SELECT d.*, 
                       p.patient_code,
                       p.first_name || ' ' || p.last_name as patient_name,
                       p.room_number as patient_room
                FROM devices d
                LEFT JOIN patients p ON d.current_patient_id = p.patient_id
                ORDER BY d.status, d.device_type
            """)
            return cur.fetchall()
        except Exception as e:
            print(f"Error getting devices: {e}")
            return []
    
    def add_device(self, device_data):
        try:
            cur = self.conn.cursor()
            
            if not device_data.get('device_code'):
                cur.execute("SELECT MAX(device_id) FROM devices")
                max_id = cur.fetchone()[0] or 0
                prefix = device_data['device_type'][:3].upper()
                device_code = f"{prefix}{max_id + 1:03d}"
            else:
                device_code = device_data['device_code']
            
            cur.execute("""
                INSERT INTO devices 
                (device_code, device_name, device_type, manufacturer, model,
                 serial_number, location, room, status, quantity, available_quantity,
                 last_calibration, next_calibration, warranty_until, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                device_code,
                device_data['device_name'],
                device_data['device_type'],
                device_data.get('manufacturer', ''),
                device_data.get('model', ''),
                device_data.get('serial_number', ''),
                device_data['location'],
                device_data.get('room', ''),
                'Available',
                device_data.get('quantity', 1),
                device_data.get('quantity', 1),
                device_data.get('last_calibration'),
                device_data.get('next_calibration'),
                device_data.get('warranty_until'),
                device_data.get('notes', '')
            ))
            
            self.log_activity(f"Added device {device_code}", 
                             f"Device: {device_data['device_name']}")
            
            self.conn.commit()
            return True, f"Device {device_code} added successfully!"
            
        except Exception as e:
            return False, f"Error: {str(e)}"
    
    def assign_device(self, device_id, patient_id):
        try:
            cur = self.conn.cursor()
            
            cur.execute("SELECT status, available_quantity FROM devices WHERE device_id = ?", (device_id,))
            device = cur.fetchone()
            
            if not device or device['available_quantity'] <= 0:
                return False, "Device not available"
            
            cur.execute("SELECT patient_code, first_name, last_name FROM patients WHERE patient_id = ?", (patient_id,))
            patient = cur.fetchone()
            
            cur.execute("""
                UPDATE devices 
                SET status = 'In Use', 
                    current_patient_id = ?,
                    available_quantity = available_quantity - 1
                WHERE device_id = ?
            """, (patient_id, device_id))
            
            cur.execute("""
                INSERT INTO device_assignments 
                (device_id, patient_id, assigned_by, notes)
                VALUES (?, ?, ?, ?)
            """, (device_id, patient_id, 'System', 'Assigned via system'))
            
            self.log_activity(f"Assigned device {device_id} to patient {patient_id}",
                             f"Device assigned to {patient['patient_code']} - {patient['first_name']} {patient['last_name']}")
            
            self.conn.commit()
            return True, "Device assigned successfully"
        except Exception as e:
            return False, f"Error: {str(e)}"
    
    def release_device(self, device_id):
        try:
            cur = self.conn.cursor()
            
            cur.execute("SELECT current_patient_id FROM devices WHERE device_id = ?", (device_id,))
            result = cur.fetchone()
            
            if not result or not result['current_patient_id']:
                return False, "Device is not assigned to any patient"
            
            patient_id = result['current_patient_id']
            
            cur.execute("""
                UPDATE device_assignments 
                SET released_at = CURRENT_TIMESTAMP
                WHERE device_id = ? AND released_at IS NULL
            """, (device_id,))
            
            cur.execute("""
                UPDATE devices 
                SET status = 'Available', 
                    current_patient_id = NULL,
                    available_quantity = available_quantity + 1
                WHERE device_id = ?
            """, (device_id,))
            
            self.log_activity(f"Released device {device_id} from patient {patient_id}")
            
            self.conn.commit()
            return True, "Device released successfully"
        except Exception as e:
            return False, f"Error: {str(e)}"
    
    def get_vital_types(self):
        try:
            cur = self.conn.cursor()
            cur.execute("SELECT vital_id, name, unit, icon FROM vital_types ORDER BY vital_id")
            return [{'vital_id': row[0], 'name': row[1], 'unit': row[2], 'icon': row[3]} for row in cur.fetchall()]
        except Exception as e:
            print(f"Error getting vital types: {e}")
            return []
    
    def add_vital_reading(self, patient_id, vital_id, value, device_id=None, note=""):
        try:
            cur = self.conn.cursor()
            
            cur.execute("SELECT * FROM vital_types WHERE vital_id = ?", (vital_id,))
            vital = cur.fetchone()
            
            is_abnormal = False
            severity = 'Normal'
            alarm_type = None
            
            if vital:
                if (vital['critical_max'] and value > vital['critical_max']) or (vital['critical_min'] and value < vital['critical_min']):
                    is_abnormal = True
                    severity = 'Critical'
                    alarm_type = 'Critical High' if value > vital['critical_max'] else 'Critical Low'
                elif value > vital['normal_max'] or value < vital['normal_min']:
                    is_abnormal = True
                    severity = 'Warning'
                    alarm_type = 'Warning High' if value > vital['normal_max'] else 'Warning Low'
            
            cur.execute("""
                INSERT INTO vital_readings 
                (patient_id, vital_id, value, device_id, is_abnormal, severity, note)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (patient_id, vital_id, value, device_id, is_abnormal, severity, note))
            
            reading_id = cur.lastrowid
            
            if is_abnormal:
                cur.execute("""
                    INSERT INTO alarms 
                    (patient_id, vital_id, value, alarm_type)
                    VALUES (?, ?, ?, ?)
                """, (patient_id, vital_id, value, alarm_type))
                
                self.log_activity(f"Alarm triggered for patient {patient_id}",
                                 f"{vital['name']}: {value} {vital['unit']} ({alarm_type})")
            
            self.conn.commit()
            
            if is_abnormal:
                return True, f"⚠️ {severity.upper()} ALARM! {vital['name']}: {value} {vital['unit']}"
            return True, f"{vital['name']} recorded: {value} {vital['unit']}"
            
        except Exception as e:
            return False, f"Error: {str(e)}"
    
    def get_recent_readings(self, limit=20):
        try:
            cur = self.conn.cursor()
            cur.execute("""
                SELECT 
                    vr.timestamp,
                    p.patient_code,
                    vt.name,
                    vt.icon,
                    vr.value,
                    vt.unit,
                    vr.severity,
                    vr.note,
                    d.device_code
                FROM vital_readings vr
                JOIN patients p ON vr.patient_id = p.patient_id
                JOIN vital_types vt ON vr.vital_id = vt.vital_id
                LEFT JOIN devices d ON vr.device_id = d.device_id
                ORDER BY vr.timestamp DESC
                LIMIT ?
            """, (limit,))
            
            return [{
                'timestamp': row[0],
                'patient_code': row[1],
                'name': row[2],
                'icon': row[3],
                'value': row[4],
                'unit': row[5],
                'severity': row[6],
                'note': row[7],
                'device': row[8]
            } for row in cur.fetchall()]
            
        except Exception as e:
            print(f"Error getting recent readings: {e}")
            return []
    
    def get_all_alarms(self, include_resolved=False):
        try:
            cur = self.conn.cursor()
            
            if include_resolved:
                cur.execute("""
                    SELECT a.*, 
                           p.patient_code,
                           p.first_name || ' ' || p.last_name as patient_name,
                           vt.name as vital_name,
                           vt.unit,
                           p.room_number
                    FROM alarms a
                    JOIN patients p ON a.patient_id = p.patient_id
                    JOIN vital_types vt ON a.vital_id = vt.vital_id
                    ORDER BY a.timestamp DESC
                """)
            else:
                cur.execute("""
                    SELECT a.*, 
                           p.patient_code,
                           p.first_name || ' ' || p.last_name as patient_name,
                           vt.name as vital_name,
                           vt.unit,
                           p.room_number
                    FROM alarms a
                    JOIN patients p ON a.patient_id = p.patient_id
                    JOIN vital_types vt ON a.vital_id = vt.vital_id
                    WHERE a.resolved = 0
                    ORDER BY a.timestamp DESC
                """)
            
            return [dict(row) for row in cur.fetchall()]
            
        except Exception as e:
            print(f"Error getting alarms: {e}")
            return []
    
    def acknowledge_alarm(self, alarm_id, acknowledged_by="System"):
        try:
            cur = self.conn.cursor()
            cur.execute("""
                UPDATE alarms 
                SET acknowledged = 1, acknowledged_by = ?, acknowledged_at = CURRENT_TIMESTAMP
                WHERE alarm_id = ?
            """, (acknowledged_by, alarm_id))
            
            self.log_activity(f"Acknowledged alarm {alarm_id}")
            
            self.conn.commit()
            return True
        except Exception as e:
            print(f"Error acknowledging alarm: {e}")
            return False
    
    def resolve_alarm(self, alarm_id, resolved_by="System", notes=""):
        try:
            cur = self.conn.cursor()
            cur.execute("""
                UPDATE alarms 
                SET resolved = 1, resolved_by = ?, resolved_at = CURRENT_TIMESTAMP,
                    resolution_notes = ?
                WHERE alarm_id = ?
            """, (resolved_by, notes, alarm_id))
            
            self.log_activity(f"Resolved alarm {alarm_id}")
            
            self.conn.commit()
            return True
        except Exception as e:
            print(f"Error resolving alarm: {e}")
            return False
    
    def get_statistics(self):
        try:
            cur = self.conn.cursor()
            
            stats = {}
            
            cur.execute("SELECT status, COUNT(*) FROM patients GROUP BY status")
            patient_status = dict(cur.fetchall())
            
            cur.execute("SELECT ward, COUNT(*) FROM patients GROUP BY ward")
            patient_ward = dict(cur.fetchall())
            
            stats['patients'] = {
                'by_status': patient_status,
                'by_ward': patient_ward,
                'total': sum(patient_status.values())
            }
            
            cur.execute("SELECT status, COUNT(*) FROM devices GROUP BY status")
            device_status = dict(cur.fetchall())
            
            cur.execute("SELECT device_type, COUNT(*) FROM devices GROUP BY device_type")
            device_type = dict(cur.fetchall())
            
            cur.execute("SELECT SUM(quantity) as total, SUM(available_quantity) as available FROM devices")
            device_qty = cur.fetchone()
            
            stats['devices'] = {
                'by_status': device_status,
                'by_type': device_type,
                'total': device_qty[0] or 0,
                'available': device_qty[1] or 0
            }
            
            cur.execute("SELECT COUNT(*) FROM alarms WHERE resolved = 0")
            active_alarms = cur.fetchone()[0]
            
            cur.execute("SELECT alarm_type, COUNT(*) FROM alarms WHERE resolved = 0 GROUP BY alarm_type")
            alarm_type = dict(cur.fetchall())
            
            stats['alarms'] = {
                'active': active_alarms,
                'by_type': alarm_type
            }
            
            cur.execute("SELECT COUNT(*) FROM vital_readings")
            total_readings = cur.fetchone()[0]
            
            cur.execute("SELECT COUNT(*) FROM vital_readings WHERE is_abnormal = 1")
            abnormal_readings = cur.fetchone()[0]
            
            stats['readings'] = {
                'total': total_readings,
                'abnormal': abnormal_readings,
                'percentage': (abnormal_readings / total_readings * 100) if total_readings > 0 else 0
            }
            
            return stats
            
        except Exception as e:
            print(f"Error getting statistics: {e}")
            return {}
    
    def log_activity(self, action, details=""):
        try:
            self.conn.execute("""
                INSERT INTO user_activity (user_action, details)
                VALUES (?, ?)
            """, (action, details))
        except Exception as e:
            print(f"Error logging activity: {e}")
    
    def get_recent_activity(self, limit=10):
        try:
            cur = self.conn.cursor()
            cur.execute("""
                SELECT user_action, details, timestamp 
                FROM user_activity 
                ORDER BY timestamp DESC 
                LIMIT ?
            """, (limit,))
            return [dict(row) for row in cur.fetchall()]
        except Exception as e:
            print(f"Error getting recent activity: {e}")
            return []
    
    def close(self):
        if self.conn:
            self.conn.close()

class HospitalSystemGUI(QMainWindow):
    
    def __init__(self):
        super().__init__()
        self.db = HospitalDatabase()
        self.init_ui()
        
        self.refresh_timer = QTimer()
        self.refresh_timer.timeout.connect(self.auto_refresh)
        self.refresh_timer.start(10000)
    
    def init_ui(self):
        self.setWindowTitle("🏥 Enhanced Hospital Management System")
        self.setGeometry(100, 100, 1400, 800)
        
        self.set_dark_theme()
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QVBoxLayout()
        central_widget.setLayout(main_layout)
        
        title = QLabel("ENHANCED HOSPITAL PATIENT & DEVICE MANAGEMENT")
        title.setFont(QFont("Arial", 18, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("color: #61affe; padding: 15px; background-color: #282c34;")
        main_layout.addWidget(title)
        
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("""
            QTabWidget::pane {
                border: 1px solid #40444c;
                background-color: #282c34;
            }
            QTabBar::tab {
                background-color: #353945;
                color: #f0f0f0;
                padding: 10px 20px;
                margin-right: 2px;
                font-weight: bold;
            }
            QTabBar::tab:selected {
                background-color: #282c34;
                color: #61affe;
                border-bottom: 2px solid #61affe;
            }
            QTabBar::tab:hover {
                background-color: #3a3f4b;
            }
        """)
        
        self.setup_patient_tab()
        self.setup_device_tab()
        self.setup_monitoring_tab()
        self.setup_alarm_tab()
        self.setup_dashboard_tab()
        
        main_layout.addWidget(self.tabs)
        
        self.statusBar().showMessage("Enhanced System Ready | Database Connected | Auto-refresh: ON")
    
    def set_dark_theme(self):
        palette = QPalette()
        
        palette.setColor(QPalette.ColorRole.Window, QColor(30, 34, 42))
        palette.setColor(QPalette.ColorRole.WindowText, QColor(240, 240, 240))
        palette.setColor(QPalette.ColorRole.Base, QColor(25, 29, 35))
        palette.setColor(QPalette.ColorRole.AlternateBase, QColor(38, 42, 50))
        palette.setColor(QPalette.ColorRole.Text, QColor(240, 240, 240))
        palette.setColor(QPalette.ColorRole.Button, QColor(45, 49, 57))
        palette.setColor(QPalette.ColorRole.ButtonText, QColor(240, 240, 240))
        palette.setColor(QPalette.ColorRole.Highlight, QColor(97, 175, 239))
        palette.setColor(QPalette.ColorRole.HighlightedText, QColor(255, 255, 255))
        
        self.setPalette(palette)
        
        self.setStyleSheet("""
            QWidget {
                color: #f0f0f0;
                background-color: #1e222a;
            }
            
            QLabel {
                color: #f0f0f0;
                font-size: 11pt;
            }
            
            QFormLayout QLabel {
                color: #f0f0f0;
                font-weight: bold;
                padding: 5px 0;
            }
            
            QLineEdit, QComboBox, QDateEdit, QTextEdit {
                background-color: #2d3139;
                border: 1px solid #40444c;
                border-radius: 4px;
                padding: 6px;
                color: #f0f0f0;
                selection-background-color: #61affe;
            }
            
            QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QTextEdit:focus {
                border: 1px solid #61affe;
            }
            
            QLineEdit::placeholder {
                color: #888888;
            }
            
            QComboBox::drop-down {
                border: none;
            }
            
            QComboBox QAbstractItemView {
                background-color: #2d3139;
                color: #f0f0f0;
                selection-background-color: #61affe;
            }
            
            QPushButton {
                background-color: #353945;
                border: 1px solid #40444c;
                border-radius: 4px;
                padding: 8px 16px;
                color: #f0f0f0;
                font-weight: bold;
            }
            
            QPushButton:hover {
                background-color: #3a3f4b;
                border: 1px solid #4a4e56;
            }
            
            QPushButton:pressed {
                background-color: #282c34;
            }
            
            QPushButton[color="green"] {
                background-color: #4CAF50;
                color: white;
            }
            
            QPushButton[color="blue"] {
                background-color: #2196F3;
                color: white;
            }
            
            QPushButton[color="orange"] {
                background-color: #FF9800;
                color: white;
            }
            
            QPushButton[color="purple"] {
                background-color: #9C27B0;
                color: white;
            }
            
            QPushButton[color="red"] {
                background-color: #F44336;
                color: white;
            }
            
            QPushButton[color="cyan"] {
                background-color: #00BCD4;
                color: white;
            }
            
            QGroupBox {
                font-weight: bold;
                border: 2px solid #40444c;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
                color: #61affe;
            }
            
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
            
            QTableWidget {
                background-color: #282c34;
                alternate-background-color: #2d3139;
                gridline-color: #40444c;
                color: #f0f0f0;
                font-size: 10pt;
            }
            
            QTableWidget::item {
                padding: 4px;
                border-bottom: 1px solid #40444c;
                color: #f0f0f0;
            }
            
            QTableWidget::item:selected {
                background-color: #61affe;
                color: white;
            }
            
            QHeaderView::section {
                background-color: #353945;
                padding: 8px;
                border: none;
                border-right: 1px solid #40444c;
                border-bottom: 2px solid #40444c;
                font-weight: bold;
                color: #f0f0f0;
            }
            
            QCheckBox {
                color: #f0f0f0;
                font-size: 11pt;
                padding: 5px;
            }
            
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
                border: 2px solid #40444c;
                border-radius: 3px;
                background-color: #2d3139;
            }
            
            QCheckBox::indicator:checked {
                background-color: #61affe;
                border: 2px solid #61affe;
                image: url('data:image/svg+xml;utf8,<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24"><path fill="white" d="M9 16.17L4.83 12l-1.42 1.41L9 19 21 7l-1.41-1.41z"/></svg>');
            }
            
            QCheckBox::indicator:hover {
                border: 2px solid #61affe;
            }
            
            QStatusBar {
                background-color: #282c34;
                color: #abb2bf;
                border-top: 1px solid #40444c;
            }
        """)
    
    def setup_patient_tab(self):
        tab = QWidget()
        layout = QVBoxLayout()
        
        top_layout = QHBoxLayout()
        
        form_group = QGroupBox("➕ Add New Patient")
        form_layout = QFormLayout()
        
        self.patient_code_input = QLineEdit()
        self.patient_code_input.setPlaceholderText("Auto-generated if empty")
        regex = QRegularExpression("^[A-Za-z0-9-]*$")
        validator = QRegularExpressionValidator(regex, self.patient_code_input)
        self.patient_code_input.setValidator(validator)
        form_layout.addRow(QLabel("Patient Code:"), self.patient_code_input)
        
        self.first_name_input = QLineEdit()
        name_regex = QRegularExpression("^[A-Za-z\\s-]*$")
        name_validator = QRegularExpressionValidator(name_regex, self.first_name_input)
        self.first_name_input.setValidator(name_validator)
        form_layout.addRow(QLabel("First Name:*"), self.first_name_input)
        
        self.last_name_input = QLineEdit()
        self.last_name_input.setValidator(name_validator)
        form_layout.addRow(QLabel("Last Name:*"), self.last_name_input)
        
        self.dob_input = QDateEdit()
        self.dob_input.setCalendarPopup(True)
        self.dob_input.setDate(QDate(1990, 1, 1))
        self.dob_input.setDisplayFormat("yyyy-MM-dd")
        form_layout.addRow(QLabel("Date of Birth:"), self.dob_input)
        
        self.gender_combo = QComboBox()
        self.gender_combo.addItems(["Male", "Female", "Other"])
        form_layout.addRow(QLabel("Gender:"), self.gender_combo)
        
        self.room_input = QLineEdit()
        self.room_input.setPlaceholderText("e.g., ICU-2, Room-304")
        room_regex = QRegularExpression("^[A-Za-z0-9\\s-]*$")
        room_validator = QRegularExpressionValidator(room_regex, self.room_input)
        self.room_input.setValidator(room_validator)
        form_layout.addRow(QLabel("Room Number:*"), self.room_input)
        
        self.ward_combo = QComboBox()
        self.ward_combo.addItems(["ICU", "General", "Cardiology", "Emergency", "Pediatrics"])
        form_layout.addRow(QLabel("Ward:"), self.ward_combo)
        
        self.status_combo = QComboBox()
        self.status_combo.addItems(["Critical", "Serious", "Stable", "Discharged"])
        form_layout.addRow(QLabel("Status:"), self.status_combo)
        
        self.blood_type_combo = QComboBox()
        self.blood_type_combo.addItems(["Unknown", "A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"])
        form_layout.addRow(QLabel("Blood Type:"), self.blood_type_combo)
        
        self.allergies_input = QLineEdit()
        self.allergies_input.setPlaceholderText("e.g., Penicillin, Latex")
        allergy_regex = QRegularExpression("^[A-Za-z0-9,\\s]*$")
        allergy_validator = QRegularExpressionValidator(allergy_regex, self.allergies_input)
        self.allergies_input.setValidator(allergy_validator)
        form_layout.addRow(QLabel("Allergies:"), self.allergies_input)
        
        self.doctor_input = QLineEdit()
        self.doctor_input.setPlaceholderText("Primary doctor")
        self.doctor_input.setValidator(name_validator)
        form_layout.addRow(QLabel("Primary Doctor:"), self.doctor_input)
        
        self.assign_device_check = QCheckBox("Auto-assign device (ICU only)")
        self.assign_device_check.setChecked(True)
        form_layout.addRow("", self.assign_device_check)
        
        button_layout = QHBoxLayout()
        add_btn = QPushButton("➕ Add Patient")
        add_btn.setProperty("color", "green")
        add_btn.clicked.connect(self.add_patient)
        button_layout.addWidget(add_btn)
        
        clear_btn = QPushButton("🗑️ Clear Form")
        clear_btn.clicked.connect(self.clear_patient_form)
        button_layout.addWidget(clear_btn)
        
        form_layout.addRow("", button_layout)
        form_group.setLayout(form_layout)
        
        stats_group = QGroupBox("📊 Quick Stats")
        stats_layout = QVBoxLayout()
        
        self.quick_stats_label = QLabel("Loading statistics...")
        self.quick_stats_label.setStyleSheet("color: #f0f0f0; font-size: 10pt; line-height: 1.5;")
        stats_layout.addWidget(self.quick_stats_label)
        
        refresh_stats_btn = QPushButton("🔄 Update Stats")
        refresh_stats_btn.setProperty("color", "blue")
        refresh_stats_btn.clicked.connect(self.update_quick_stats)
        stats_layout.addWidget(refresh_stats_btn)
        
        stats_group.setLayout(stats_layout)
        
        top_layout.addWidget(form_group, 2)
        top_layout.addWidget(stats_group, 1)
        layout.addLayout(top_layout)
        
        table_group = QGroupBox("📋 Patient List")
        table_layout = QVBoxLayout()
        
        filter_layout = QHBoxLayout()
        filter_layout.addWidget(QLabel("Search:"))
        self.patient_search_input = QLineEdit()
        self.patient_search_input.setPlaceholderText("Search patients...")
        self.patient_search_input.textChanged.connect(self.filter_patients)
        filter_layout.addWidget(self.patient_search_input)
        
        filter_layout.addWidget(QLabel("Status:"))
        self.patient_status_filter = QComboBox()
        self.patient_status_filter.addItem("All")
        self.patient_status_filter.addItems(["Critical", "Serious", "Stable", "Discharged"])
        self.patient_status_filter.currentTextChanged.connect(self.filter_patients)
        filter_layout.addWidget(self.patient_status_filter)
        
        filter_layout.addWidget(QLabel("Ward:"))
        self.patient_ward_filter = QComboBox()
        self.patient_ward_filter.addItem("All")
        self.patient_ward_filter.addItems(["ICU", "General", "Cardiology", "Emergency", "Pediatrics"])
        self.patient_ward_filter.currentTextChanged.connect(self.filter_patients)
        filter_layout.addWidget(self.patient_ward_filter)
        
        table_layout.addLayout(filter_layout)
        
        self.patients_table = QTableWidget()
        self.patients_table.setColumnCount(11)
        self.patients_table.setHorizontalHeaderLabels([
            "Code", "Name", "Ward", "Room", "Status", "Blood", "Device", "Doctor", "Admitted", "Age", "Actions"
        ])
        self.patients_table.horizontalHeader().setStretchLastSection(True)
        self.patients_table.setAlternatingRowColors(True)
        table_layout.addWidget(self.patients_table)
        
        action_layout = QHBoxLayout()
        refresh_btn = QPushButton("🔄 Refresh List")
        refresh_btn.setProperty("color", "blue")
        refresh_btn.clicked.connect(self.load_patients)
        action_layout.addWidget(refresh_btn)
        
        export_btn = QPushButton("💾 Export")
        export_btn.setProperty("color", "cyan")
        export_btn.clicked.connect(self.export_patients)
        action_layout.addWidget(export_btn)
        
        action_layout.addStretch()
        table_layout.addLayout(action_layout)
        
        table_group.setLayout(table_layout)
        layout.addWidget(table_group)
        
        tab.setLayout(layout)
        self.tabs.addTab(tab, "👥 Patients")
        
        self.load_patients()
        self.update_quick_stats()
    
    def setup_device_tab(self):
        tab = QWidget()
        layout = QVBoxLayout()
        
        form_group = QGroupBox("➕ Add New Device")
        form_layout = QFormLayout()
        
        self.device_code_input = QLineEdit()
        self.device_code_input.setPlaceholderText("Auto-generated if empty")
        code_regex = QRegularExpression("^[A-Za-z0-9-]*$")
        code_validator = QRegularExpressionValidator(code_regex, self.device_code_input)
        self.device_code_input.setValidator(code_validator)
        form_layout.addRow(QLabel("Device Code:"), self.device_code_input)
        
        self.device_name_input = QLineEdit()
        self.device_name_input.setPlaceholderText("e.g., Philips IntelliVue MX450")
        name_regex = QRegularExpression("^[A-Za-z0-9\\s\\-\\.,&]*$")
        name_validator = QRegularExpressionValidator(name_regex, self.device_name_input)
        self.device_name_input.setValidator(name_validator)
        form_layout.addRow(QLabel("Device Name:*"), self.device_name_input)
        
        self.device_type_combo = QComboBox()
        self.device_type_combo.addItems(["Monitor", "Ventilator", "ECG", "Infusion Pump", "Defibrillator"])
        form_layout.addRow(QLabel("Device Type:"), self.device_type_combo)
        
        self.device_manufacturer_input = QLineEdit()
        self.device_manufacturer_input.setPlaceholderText("e.g., Philips")
        self.device_manufacturer_input.setValidator(name_validator)
        form_layout.addRow(QLabel("Manufacturer:"), self.device_manufacturer_input)
        
        self.device_model_input = QLineEdit()
        self.device_model_input.setPlaceholderText("e.g., MX450")
        self.device_model_input.setValidator(name_validator)
        form_layout.addRow(QLabel("Model:"), self.device_model_input)
        
        self.device_serial_input = QLineEdit()
        self.device_serial_input.setPlaceholderText("Serial number")
        serial_regex = QRegularExpression("^[A-Za-z0-9-]*$")
        serial_validator = QRegularExpressionValidator(serial_regex, self.device_serial_input)
        self.device_serial_input.setValidator(serial_validator)
        form_layout.addRow(QLabel("Serial Number:"), self.device_serial_input)
        
        self.device_location_input = QLineEdit()
        self.device_location_input.setPlaceholderText("e.g., ICU Room 2")
        location_regex = QRegularExpression("^[A-Za-z0-9\\s-]*$")
        location_validator = QRegularExpressionValidator(location_regex, self.device_location_input)
        self.device_location_input.setValidator(location_validator)
        form_layout.addRow(QLabel("Location:*"), self.device_location_input)
        
        self.device_room_input = QLineEdit()
        self.device_room_input.setPlaceholderText("e.g., ICU-2")
        self.device_room_input.setValidator(location_validator)
        form_layout.addRow(QLabel("Room:"), self.device_room_input)
        
        self.device_quantity_input = QLineEdit()
        self.device_quantity_input.setPlaceholderText("1")
        self.device_quantity_input.setText("1")
        int_validator = QIntValidator(1, 999, self.device_quantity_input)
        self.device_quantity_input.setValidator(int_validator)
        form_layout.addRow(QLabel("Quantity:"), self.device_quantity_input)
        
        button_layout = QHBoxLayout()
        add_device_btn = QPushButton("➕ Add Device")
        add_device_btn.setProperty("color", "green")
        add_device_btn.clicked.connect(self.add_device)
        button_layout.addWidget(add_device_btn)
        
        clear_device_btn = QPushButton("🗑️ Clear Form")
        clear_device_btn.clicked.connect(self.clear_device_form)
        button_layout.addWidget(clear_device_btn)
        
        form_layout.addRow("", button_layout)
        form_group.setLayout(form_layout)
        layout.addWidget(form_group)
        
        table_group = QGroupBox("💻 Device Inventory")
        table_layout = QVBoxLayout()
        
        device_filter_layout = QHBoxLayout()
        device_filter_layout.addWidget(QLabel("Search:"))
        self.device_search_input = QLineEdit()
        self.device_search_input.setPlaceholderText("Search devices...")
        self.device_search_input.textChanged.connect(self.filter_devices)
        device_filter_layout.addWidget(self.device_search_input)
        
        device_filter_layout.addWidget(QLabel("Status:"))
        self.device_status_filter = QComboBox()
        self.device_status_filter.addItem("All")
        self.device_status_filter.addItems(["Available", "In Use", "Maintenance", "Calibration Due"])
        self.device_status_filter.currentTextChanged.connect(self.filter_devices)
        device_filter_layout.addWidget(self.device_status_filter)
        
        device_filter_layout.addWidget(QLabel("Type:"))
        self.device_type_filter = QComboBox()
        self.device_type_filter.addItem("All")
        self.device_type_filter.addItems(["Monitor", "Ventilator", "ECG", "Infusion Pump", "Defibrillator"])
        self.device_type_filter.currentTextChanged.connect(self.filter_devices)
        device_filter_layout.addWidget(self.device_type_filter)
        
        table_layout.addLayout(device_filter_layout)
        
        self.devices_table = QTableWidget()
        self.devices_table.setColumnCount(10)
        self.devices_table.setHorizontalHeaderLabels([
            "Code", "Name", "Type", "Location", "Status", "Qty", "Avail", "Patient", "Calibration", "Warranty"
        ])
        self.devices_table.horizontalHeader().setStretchLastSection(True)
        self.devices_table.setAlternatingRowColors(True)
        table_layout.addWidget(self.devices_table)
        
        device_action_layout = QHBoxLayout()
        refresh_devices_btn = QPushButton("🔄 Refresh Devices")
        refresh_devices_btn.setProperty("color", "blue")
        refresh_devices_btn.clicked.connect(self.load_devices)
        device_action_layout.addWidget(refresh_devices_btn)
        
        calibrate_btn = QPushButton("📏 Calibrate Selected")
        calibrate_btn.setProperty("color", "orange")
        calibrate_btn.clicked.connect(self.calibrate_device)
        device_action_layout.addWidget(calibrate_btn)
        
        maintenance_btn = QPushButton("🔧 Maintenance")
        maintenance_btn.setProperty("color", "red")
        maintenance_btn.clicked.connect(self.set_maintenance)
        device_action_layout.addWidget(maintenance_btn)
        
        device_action_layout.addStretch()
        table_layout.addLayout(device_action_layout)
        
        table_group.setLayout(table_layout)
        layout.addWidget(table_group)
        
        tab.setLayout(layout)
        self.tabs.addTab(tab, "💻 Devices")
        
        self.load_devices()
    
    def setup_monitoring_tab(self):
        tab = QWidget()
        layout = QVBoxLayout()
        
        controls_group = QGroupBox("🩺 Add Vital Reading")
        controls_layout = QFormLayout()
        
        self.monitor_patient_combo = QComboBox()
        self.monitor_patient_combo.addItem("Select Patient...", None)
        controls_layout.addRow(QLabel("Patient:*"), self.monitor_patient_combo)
        
        self.vital_combo = QComboBox()
        self.vital_combo.addItem("Select Vital Sign...", None)
        vitals = self.db.get_vital_types()
        for vital in vitals:
            self.vital_combo.addItem(f"{vital['icon']} {vital['name']} ({vital['unit']})", vital['vital_id'])
        controls_layout.addRow(QLabel("Vital Sign:*"), self.vital_combo)
        
        self.value_input = QLineEdit()
        self.value_input.setPlaceholderText("Enter value")
        double_validator = QDoubleValidator(0.0, 999.99, 2, self.value_input)
        double_validator.setNotation(QDoubleValidator.Notation.StandardNotation)
        self.value_input.setValidator(double_validator)
        controls_layout.addRow(QLabel("Value:*"), self.value_input)
        
        self.monitor_device_combo = QComboBox()
        self.monitor_device_combo.addItem("Manual Entry", None)
        controls_layout.addRow(QLabel("Device:"), self.monitor_device_combo)
        
        self.monitor_notes_input = QLineEdit()
        self.monitor_notes_input.setPlaceholderText("Notes (optional)")
        controls_layout.addRow(QLabel("Notes:"), self.monitor_notes_input)
        
        self.threshold_info = QLabel("Normal ranges: HR: 60-100 bpm | SpO₂: 95-100% | Temp: 36-37.5°C")
        self.threshold_info.setStyleSheet("color: #888888; font-size: 9pt; font-style: italic;")
        controls_layout.addRow(QLabel(""), self.threshold_info)
        
        quick_buttons_layout = QHBoxLayout()
        hr_btn = QPushButton("❤️ Heart Rate")
        hr_btn.setProperty("color", "red")
        hr_btn.clicked.connect(lambda: self.quick_vital_entry(1, 72))
        quick_buttons_layout.addWidget(hr_btn)
        
        spo2_btn = QPushButton("🫁 SpO₂")
        spo2_btn.setProperty("color", "blue")
        spo2_btn.clicked.connect(lambda: self.quick_vital_entry(2, 97))
        quick_buttons_layout.addWidget(spo2_btn)
        
        temp_btn = QPushButton("🌡️ Temperature")
        temp_btn.setProperty("color", "orange")
        temp_btn.clicked.connect(lambda: self.quick_vital_entry(3, 36.8))
        quick_buttons_layout.addWidget(temp_btn)
        
        bp_btn = QPushButton("💓 Blood Pressure")
        bp_btn.setProperty("color", "purple")
        bp_btn.clicked.connect(lambda: self.quick_vital_entry(4, 120))
        quick_buttons_layout.addWidget(bp_btn)
        
        controls_layout.addRow("Quick Entry:", quick_buttons_layout)
        
        add_btn = QPushButton("📝 Add Reading")
        add_btn.setProperty("color", "green")
        add_btn.clicked.connect(self.add_vital_reading)
        controls_layout.addRow("", add_btn)
        
        controls_group.setLayout(controls_layout)
        layout.addWidget(controls_group)
        
        readings_group = QGroupBox("📊 Recent Vital Readings")
        readings_layout = QVBoxLayout()
        
        self.readings_table = QTableWidget()
        self.readings_table.setColumnCount(8)
        self.readings_table.setHorizontalHeaderLabels([
            "Time", "Patient", "Vital", "Value", "Status", "Device", "Notes", "Severity"
        ])
        self.readings_table.horizontalHeader().setStretchLastSection(True)
        self.readings_table.setAlternatingRowColors(True)
        readings_layout.addWidget(self.readings_table)
        
        readings_action_layout = QHBoxLayout()
        refresh_readings_btn = QPushButton("🔄 Refresh Readings")
        refresh_readings_btn.setProperty("color", "blue")
        refresh_readings_btn.clicked.connect(self.load_recent_readings)
        readings_action_layout.addWidget(refresh_readings_btn)
        
        clear_old_btn = QPushButton("🗑️ Clear Old Readings")
        clear_old_btn.setProperty("color", "orange")
        clear_old_btn.clicked.connect(self.clear_old_readings)
        readings_action_layout.addWidget(clear_old_btn)
        
        readings_action_layout.addStretch()
        readings_layout.addLayout(readings_action_layout)
        
        readings_group.setLayout(readings_layout)
        layout.addWidget(readings_group)
        
        tab.setLayout(layout)
        self.tabs.addTab(tab, "🩺 Monitoring")
        
        self.load_monitor_patients()
        self.load_monitor_devices()
        self.load_recent_readings()
        
        self.vital_combo.currentIndexChanged.connect(self.update_threshold_info)
    
    def setup_alarm_tab(self):
        tab = QWidget()
        layout = QVBoxLayout()
        
        filter_group = QGroupBox("🔍 Filter Alarms")
        filter_layout = QFormLayout()
        
        filter_row = QHBoxLayout()
        filter_row.addWidget(QLabel("Severity:"))
        self.alarm_severity_filter = QComboBox()
        self.alarm_severity_filter.addItem("All")
        self.alarm_severity_filter.addItems(["Critical", "Warning"])
        filter_row.addWidget(self.alarm_severity_filter)
        
        filter_row.addWidget(QLabel("Status:"))
        self.alarm_status_filter = QComboBox()
        self.alarm_status_filter.addItem("Active Alarms")
        self.alarm_status_filter.addItems(["All Alarms", "Acknowledged", "Resolved"])
        filter_row.addWidget(self.alarm_status_filter)
        
        filter_row.addWidget(QLabel("Type:"))
        self.alarm_type_filter = QComboBox()
        self.alarm_type_filter.addItem("All Types")
        self.alarm_type_filter.addItems(["Critical High", "Critical Low", "Warning High", "Warning Low"])
        filter_row.addWidget(self.alarm_type_filter)
        
        filter_layout.addRow(filter_row)
        filter_group.setLayout(filter_layout)
        layout.addWidget(filter_group)
        
        self.alarm_severity_filter.currentTextChanged.connect(self.load_alarms)
        self.alarm_status_filter.currentTextChanged.connect(self.load_alarms)
        self.alarm_type_filter.currentTextChanged.connect(self.load_alarms)
        
        table_group = QGroupBox("🚨 Alarms")
        table_layout = QVBoxLayout()
        
        self.alarms_table = QTableWidget()
        self.alarms_table.setColumnCount(10)
        self.alarms_table.setHorizontalHeaderLabels([
            "Time", "Patient", "Room", "Vital", "Value", "Type", "Acknowledged", "Resolved", "Duration", "Actions"
        ])
        self.alarms_table.horizontalHeader().setStretchLastSection(True)
        self.alarms_table.setAlternatingRowColors(True)
        table_layout.addWidget(self.alarms_table)
        
        action_layout = QHBoxLayout()
        ack_all_btn = QPushButton("✅ Acknowledge All")
        ack_all_btn.setProperty("color", "orange")
        ack_all_btn.clicked.connect(self.acknowledge_all_alarms)
        action_layout.addWidget(ack_all_btn)
        
        resolve_all_btn = QPushButton("✓ Resolve All")
        resolve_all_btn.setProperty("color", "green")
        resolve_all_btn.clicked.connect(self.resolve_all_alarms)
        action_layout.addWidget(resolve_all_btn)
        
        refresh_alarms_btn = QPushButton("🔄 Refresh Alarms")
        refresh_alarms_btn.setProperty("color", "blue")
        refresh_alarms_btn.clicked.connect(self.load_alarms)
        action_layout.addWidget(refresh_alarms_btn)
        
        clear_resolved_btn = QPushButton("🗑️ Clear Resolved")
        clear_resolved_btn.setProperty("color", "red")
        clear_resolved_btn.clicked.connect(self.clear_resolved_alarms)
        action_layout.addWidget(clear_resolved_btn)
        
        action_layout.addStretch()
        table_layout.addLayout(action_layout)
        
        table_group.setLayout(table_layout)
        layout.addWidget(table_group)
        
        stats_group = QGroupBox("📈 Alarm Statistics")
        stats_layout = QVBoxLayout()
        
        self.alarm_stats_label = QLabel("Loading alarm statistics...")
        self.alarm_stats_label.setStyleSheet("color: #f0f0f0; font-size: 10pt; line-height: 1.5;")
        stats_layout.addWidget(self.alarm_stats_label)
        
        stats_group.setLayout(stats_layout)
        layout.addWidget(stats_group)
        
        tab.setLayout(layout)
        self.tabs.addTab(tab, "🚨 Alarms")
        
        self.load_alarms()
        self.update_alarm_stats()
    
    def setup_dashboard_tab(self):
        tab = QWidget()
        layout = QVBoxLayout()
        
        summary_group = QGroupBox("📊 System Overview")
        summary_layout = QVBoxLayout()
        
        self.summary_label = QLabel("Loading system overview...")
        self.summary_label.setStyleSheet("color: #f0f0f0; font-size: 11pt; line-height: 1.6;")
        summary_layout.addWidget(self.summary_label)
        
        refresh_summary_btn = QPushButton("🔄 Refresh Overview")
        refresh_summary_btn.setProperty("color", "blue")
        refresh_summary_btn.clicked.connect(self.refresh_dashboard)
        summary_layout.addWidget(refresh_summary_btn)
        
        summary_group.setLayout(summary_layout)
        layout.addWidget(summary_group)
        
        activity_group = QGroupBox("📋 Recent Activity")
        activity_layout = QVBoxLayout()
        
        self.activity_table = QTableWidget()
        self.activity_table.setColumnCount(3)
        self.activity_table.setHorizontalHeaderLabels(["Time", "Action", "Details"])
        self.activity_table.horizontalHeader().setStretchLastSection(True)
        self.activity_table.setMaximumHeight(150)
        activity_layout.addWidget(self.activity_table)
        
        activity_group.setLayout(activity_layout)
        layout.addWidget(activity_group)
        
        critical_group = QGroupBox("⚠️ Critical Information")
        critical_layout = QVBoxLayout()
        
        self.critical_label = QLabel("No critical issues detected.")
        self.critical_label.setStyleSheet("color: #f0f0f0; font-size: 10pt; line-height: 1.5;")
        critical_layout.addWidget(self.critical_label)
        
        critical_group.setLayout(critical_layout)
        layout.addWidget(critical_group)
        
        actions_group = QGroupBox("⚙️ System Actions")
        actions_layout = QHBoxLayout()
        
        verify_db_btn = QPushButton("✅ Verify Database")
        verify_db_btn.setProperty("color", "green")
        verify_db_btn.clicked.connect(self.verify_database)
        actions_layout.addWidget(verify_db_btn)
        
        export_data_btn = QPushButton("💾 Export Data")
        export_data_btn.setProperty("color", "blue")
        export_data_btn.clicked.connect(self.export_data)
        actions_layout.addWidget(export_data_btn)
        
        backup_btn = QPushButton("💿 Backup")
        backup_btn.setProperty("color", "purple")
        backup_btn.clicked.connect(self.backup_database)
        actions_layout.addWidget(backup_btn)
        
        reset_btn = QPushButton("🔄 Reset System")
        reset_btn.setProperty("color", "red")
        reset_btn.clicked.connect(self.reset_database)
        actions_layout.addWidget(reset_btn)
        
        actions_group.setLayout(actions_layout)
        layout.addWidget(actions_group)
        
        layout.addStretch()
        tab.setLayout(layout)
        self.tabs.addTab(tab, "📊 Dashboard")
        
        self.refresh_dashboard()
    
    def update_threshold_info(self):
        vital_id = self.vital_combo.currentData()
        if not vital_id:
            return
        
        thresholds = {
            1: "Normal range: 60-100 bpm (Critical: <50 or >120 bpm)",
            2: "Normal range: 95-100% (Critical: <90%)",
            3: "Normal range: 36-37.5°C (Critical: <35 or >39°C)",
            4: "Normal range: 90-120 mmHg (Critical: <80 or >140 mmHg)",
            5: "Normal range: 60-80 mmHg (Critical: <50 or >90 mmHg)",
            6: "Normal range: 12-20 bpm (Critical: <8 or >25 bpm)"
        }
        
        info = thresholds.get(vital_id, "Enter value")
        self.threshold_info.setText(info)
    
    def quick_vital_entry(self, vital_id, default_value):
        if self.monitor_patient_combo.currentIndex() == 0:
            QMessageBox.warning(self, "Error", "Please select a patient first!")
            return
        
        index = self.vital_combo.findData(vital_id)
        if index >= 0:
            self.vital_combo.setCurrentIndex(index)
        
        self.value_input.setText(str(default_value))
        
        self.value_input.setFocus()
        self.value_input.selectAll()
    
    def load_patients(self):
        patients = self.db.get_all_patients()
        self.all_patients = []
        for patient in patients:
            self.all_patients.append({
                'patient_id': patient['patient_id'],
                'patient_code': patient['patient_code'],
                'first_name': patient['first_name'],
                'last_name': patient['last_name'],
                'date_of_birth': patient['date_of_birth'],
                'gender': patient['gender'],
                'admission_date': patient['admission_date'],
                'room_number': patient['room_number'],
                'ward': patient['ward'],
                'status': patient['status'],
                'blood_type': patient['blood_type'],
                'allergies': patient['allergies'],
                'primary_doctor': patient['primary_doctor'],
                'current_device': patient['current_device'],
                'device_name': patient['device_name']
            })
        self.filter_patients()
    
    def filter_patients(self):
        if not hasattr(self, 'all_patients'):
            return
            
        search_text = self.patient_search_input.text().lower()
        status_filter = self.patient_status_filter.currentText()
        ward_filter = self.patient_ward_filter.currentText()
        
        patients = self.all_patients
        
        if search_text:
            patients = [
                p for p in self.all_patients
                if (search_text in str(p['patient_code']).lower() or
                    search_text in str(p['first_name']).lower() or
                    search_text in str(p['last_name']).lower() or
                    search_text in str(p['room_number']).lower() or
                    search_text in str(p['primary_doctor']).lower())
            ]
        
        if status_filter != "All":
            patients = [p for p in patients if p['status'] == status_filter]
        
        if ward_filter != "All":
            patients = [p for p in patients if p['ward'] == ward_filter]
        
        self.patients_table.setRowCount(len(patients))
        
        for i, patient in enumerate(patients):
            from datetime import datetime
            dob = datetime.strptime(patient['date_of_birth'], '%Y-%m-%d')
            age = datetime.now().year - dob.year
            
            self.patients_table.setItem(i, 0, QTableWidgetItem(patient['patient_code']))
            
            name_item = QTableWidgetItem(f"{patient['first_name']} {patient['last_name']}")
            self.patients_table.setItem(i, 1, name_item)
            
            self.patients_table.setItem(i, 2, QTableWidgetItem(patient['ward']))
            self.patients_table.setItem(i, 3, QTableWidgetItem(patient['room_number']))
            
            status_item = QTableWidgetItem(patient['status'])
            if patient['status'] == 'Critical':
                status_item.setForeground(QBrush(QColor("#F44336")))
            elif patient['status'] == 'Serious':
                status_item.setForeground(QBrush(QColor("#FF9800")))
            elif patient['status'] == 'Stable':
                status_item.setForeground(QBrush(QColor("#4CAF50")))
            else:
                status_item.setForeground(QBrush(QColor("#9E9E9E")))
            self.patients_table.setItem(i, 4, status_item)
            
            self.patients_table.setItem(i, 5, QTableWidgetItem(patient['blood_type']))
            
            device_text = patient['current_device'] or "None"
            if patient['device_name']:
                device_text += f" ({patient['device_name']})"
            device_item = QTableWidgetItem(device_text)
            self.patients_table.setItem(i, 6, device_item)
            
            self.patients_table.setItem(i, 7, QTableWidgetItem(patient['primary_doctor'] or ""))
            self.patients_table.setItem(i, 8, QTableWidgetItem(patient['admission_date']))
            self.patients_table.setItem(i, 9, QTableWidgetItem(str(age)))
            
            action_widget = QWidget()
            action_layout = QHBoxLayout()
            action_layout.setContentsMargins(2, 2, 2, 2)
            
            view_btn = QPushButton("👁️")
            view_btn.setFixedSize(30, 25)
            view_btn.clicked.connect(lambda checked, p=patient: self.view_patient_details(p))
            action_layout.addWidget(view_btn)
            
            if patient['status'] != 'Discharged':
                vitals_btn = QPushButton("❤️")
                vitals_btn.setFixedSize(30, 25)
                vitals_btn.clicked.connect(lambda checked, p=patient: self.view_patient_vitals(p))
                action_layout.addWidget(vitals_btn)
                
                assign_btn = QPushButton("💻")
                assign_btn.setFixedSize(30, 25)
                assign_btn.clicked.connect(lambda checked, p=patient: self.assign_device_to_patient(p))
                action_layout.addWidget(assign_btn)
            
            action_widget.setLayout(action_layout)
            self.patients_table.setCellWidget(i, 10, action_widget)
        
        self.patients_table.resizeColumnsToContents()
    
    def update_quick_stats(self):
        stats = self.db.get_statistics()
        
        patient_stats = stats.get('patients', {})
        device_stats = stats.get('devices', {})
        alarm_stats = stats.get('alarms', {})
        
        text = f"""
        <b>Patient Statistics:</b><br>
        • Total: {patient_stats.get('total', 0)}<br>
        • Critical: {patient_stats.get('by_status', {}).get('Critical', 0)}<br>
        • Serious: {patient_stats.get('by_status', {}).get('Serious', 0)}<br>
        • Stable: {patient_stats.get('by_status', {}).get('Stable', 0)}<br>
        <br>
        <b>Device Statistics:</b><br>
        • Total: {device_stats.get('total', 0)}<br>
        • Available: {device_stats.get('available', 0)}<br>
        • In Use: {device_stats.get('by_status', {}).get('In Use', 0)}<br>
        <br>
        <b>Alarm Statistics:</b><br>
        • Active: {alarm_stats.get('active', 0)}
        """
        
        self.quick_stats_label.setText(text)
    
    def add_patient(self):
        first = self.first_name_input.text().strip()
        last = self.last_name_input.text().strip()
        room = self.room_input.text().strip()
        
        if not all([first, last, room]):
            QMessageBox.warning(self, "Error", "Please fill in all required fields (*)")
            return
        
        if not first.isalpha() or not last.isalpha():
            QMessageBox.warning(self, "Error", "First and last names should contain only letters")
            return
        
        patient_data = {
            'patient_code': self.patient_code_input.text().strip(),
            'first_name': first,
            'last_name': last,
            'dob': self.dob_input.date().toString("yyyy-MM-dd"),
            'gender': self.gender_combo.currentText(),
            'room_number': room,
            'ward': self.ward_combo.currentText(),
            'status': self.status_combo.currentText(),
            'blood_type': self.blood_type_combo.currentText(),
            'allergies': self.allergies_input.text().strip() or "None",
            'primary_doctor': self.doctor_input.text().strip(),
            'assign_device': self.assign_device_check.isChecked()
        }
        
        success, message = self.db.add_patient(patient_data)
        
        if success:
            QMessageBox.information(self, "Success", message)
            self.clear_patient_form()
            self.load_patients()
            self.load_monitor_patients()
            self.update_quick_stats()
            self.refresh_dashboard()
        else:
            QMessageBox.warning(self, "Error", message)
    
    def clear_patient_form(self):
        self.patient_code_input.clear()
        self.first_name_input.clear()
        self.last_name_input.clear()
        self.dob_input.setDate(QDate(1990, 1, 1))
        self.gender_combo.setCurrentIndex(0)
        self.room_input.clear()
        self.ward_combo.setCurrentIndex(0)
        self.status_combo.setCurrentIndex(2)
        self.blood_type_combo.setCurrentIndex(0)
        self.allergies_input.clear()
        self.doctor_input.clear()
        self.assign_device_check.setChecked(True)
    
    def view_patient_details(self, patient):
        from PyQt6.QtWidgets import QDialog, QDialogButtonBox
        
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Patient Details - {patient['patient_code']}")
        dialog.setMinimumWidth(500)
        
        layout = QVBoxLayout()
        
        details = QTextEdit()
        details.setReadOnly(True)
        details.setHtml(f"""
        <div style="font-family: Arial; font-size: 11pt;">
            <h2 style="color: #61affe;">Patient Details</h2>
            <table style="width: 100%; border-collapse: collapse;">
                <tr><td style="padding: 6px; font-weight: bold; width: 40%;">Patient Code:</td><td style="padding: 6px;">{patient['patient_code']}</td></tr>
                <tr><td style="padding: 6px; font-weight: bold;">Name:</td><td style="padding: 6px;">{patient['first_name']} {patient['last_name']}</td></tr>
                <tr><td style="padding: 6px; font-weight: bold;">Date of Birth:</td><td style="padding: 6px;">{patient['date_of_birth']}</td></tr>
                <tr><td style="padding: 6px; font-weight: bold;">Gender:</td><td style="padding: 6px;">{patient['gender']}</td></tr>
                <tr><td style="padding: 6px; font-weight: bold;">Ward:</td><td style="padding: 6px;">{patient['ward']}</td></tr>
                <tr><td style="padding: 6px; font-weight: bold;">Room:</td><td style="padding: 6px;">{patient['room_number']}</td></tr>
                <tr><td style="padding: 6px; font-weight: bold;">Status:</td><td style="padding: 6px;">{patient['status']}</td></tr>
                <tr><td style="padding: 6px; font-weight: bold;">Blood Type:</td><td style="padding: 6px;">{patient['blood_type']}</td></tr>
                <tr><td style="padding: 6px; font-weight: bold;">Allergies:</td><td style="padding: 6px;">{patient['allergies']}</td></tr>
                <tr><td style="padding: 6px; font-weight: bold;">Primary Doctor:</td><td style="padding: 6px;">{patient['primary_doctor'] or 'Not assigned'}</td></tr>
                <tr><td style="padding: 6px; font-weight: bold;">Assigned Device:</td><td style="padding: 6px;">{patient['current_device'] or 'None'}</td></tr>
                <tr><td style="padding: 6px; font-weight: bold;">Admission Date:</td><td style="padding: 6px;">{patient['admission_date']}</td></tr>
            </table>
        </div>
        """)
        layout.addWidget(details)
        
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(dialog.close)
        layout.addWidget(close_btn)
        
        dialog.setLayout(layout)
        dialog.exec()
    
    def view_patient_vitals(self, patient):
        self.tabs.setCurrentIndex(2)
        index = self.monitor_patient_combo.findData(patient['patient_id'])
        if index >= 0:
            self.monitor_patient_combo.setCurrentIndex(index)
    
    def assign_device_to_patient(self, patient):
        devices = self.db.get_all_devices()
        available_devices = [d for d in devices if d['available_quantity'] > 0]
        
        if not available_devices:
            QMessageBox.warning(self, "No Devices", "No devices available for assignment!")
            return
        
        from PyQt6.QtWidgets import QDialog, QDialogButtonBox
        
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Assign Device to {patient['patient_code']}")
        
        layout = QVBoxLayout()
        
        device_combo = QComboBox()
        device_combo.addItem("Select Device...", None)
        for device in available_devices:
            device_combo.addItem(
                f"{device['device_code']} - {device['device_name']} ({device['available_quantity']} available)",
                device['device_id']
            )
        
        layout.addWidget(QLabel("Select Device:"))
        layout.addWidget(device_combo)
        
        button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | 
                                     QDialogButtonBox.StandardButton.Cancel)
        button_box.accepted.connect(dialog.accept)
        button_box.rejected.connect(dialog.reject)
        layout.addWidget(button_box)
        
        dialog.setLayout(layout)
        
        if dialog.exec() == QDialog.DialogCode.Accepted:
            device_id = device_combo.currentData()
            if device_id:
                success, message = self.db.assign_device(device_id, patient['patient_id'])
                if success:
                    QMessageBox.information(self, "Success", message)
                    self.load_patients()
                    self.load_devices()
                    self.load_monitor_devices()
                else:
                    QMessageBox.warning(self, "Error", message)
    
    def export_patients(self):
        QMessageBox.information(self, "Export", "Patient export feature would save data to CSV file")
    
    def load_devices(self):
        devices = self.db.get_all_devices()
        self.all_devices = []
        for device in devices:
            self.all_devices.append({
                'device_id': device['device_id'],
                'device_code': device['device_code'],
                'device_name': device['device_name'],
                'device_type': device['device_type'],
                'manufacturer': device['manufacturer'],
                'model': device['model'],
                'serial_number': device['serial_number'],
                'location': device['location'],
                'room': device['room'],
                'status': device['status'],
                'current_patient_id': device['current_patient_id'],
                'patient_code': device['patient_code'],
                'patient_name': device['patient_name'],
                'patient_room': device['patient_room'],
                'quantity': device['quantity'],
                'available_quantity': device['available_quantity'],
                'last_calibration': device['last_calibration'],
                'next_calibration': device['next_calibration'],
                'warranty_until': device['warranty_until'],
                'notes': device['notes']
            })
        self.filter_devices()
    
    def filter_devices(self):
        if not hasattr(self, 'all_devices'):
            return
            
        search_text = self.device_search_input.text().lower()
        status_filter = self.device_status_filter.currentText()
        type_filter = self.device_type_filter.currentText()
        
        devices = self.all_devices
        
        if search_text:
            devices = [
                d for d in self.all_devices
                if (search_text in str(d['device_code']).lower() or
                    search_text in str(d['device_name']).lower() or
                    search_text in str(d['location']).lower() or
                    search_text in str(d['serial_number']).lower())
            ]
        
        if status_filter != "All":
            devices = [d for d in devices if d['status'] == status_filter]
        
        if type_filter != "All":
            devices = [d for d in devices if d['device_type'] == type_filter]
        
        self.devices_table.setRowCount(len(devices))
        
        for i, device in enumerate(devices):
            self.devices_table.setItem(i, 0, QTableWidgetItem(device['device_code']))
            self.devices_table.setItem(i, 1, QTableWidgetItem(device['device_name']))
            self.devices_table.setItem(i, 2, QTableWidgetItem(device['device_type']))
            self.devices_table.setItem(i, 3, QTableWidgetItem(device['location']))
            
            status_item = QTableWidgetItem(device['status'])
            if device['status'] == 'Available':
                status_item.setForeground(QBrush(QColor("#4CAF50")))
            elif device['status'] == 'In Use':
                status_item.setForeground(QBrush(QColor("#2196F3")))
            elif device['status'] == 'Maintenance':
                status_item.setForeground(QBrush(QColor("#FF9800")))
            else:
                status_item.setForeground(QBrush(QColor("#F44336")))
            self.devices_table.setItem(i, 4, status_item)
            
            self.devices_table.setItem(i, 5, QTableWidgetItem(str(device['quantity'])))
            
            avail_item = QTableWidgetItem(str(device['available_quantity']))
            if device['available_quantity'] > 0:
                avail_item.setForeground(QBrush(QColor("#4CAF50")))
            else:
                avail_item.setForeground(QBrush(QColor("#F44336")))
            self.devices_table.setItem(i, 6, avail_item)
            
            patient_text = device['patient_name'] or "None"
            if device['patient_code']:
                patient_text = f"{device['patient_code']} - {patient_text}"
            if device['patient_room']:
                patient_text += f" ({device['patient_room']})"
            patient_item = QTableWidgetItem(patient_text)
            self.devices_table.setItem(i, 7, patient_item)
            
            cal_date = device['next_calibration'] or "N/A"
            cal_item = QTableWidgetItem(str(cal_date))
            if cal_date != "N/A":
                try:
                    from datetime import datetime
                    cal_dt = datetime.strptime(cal_date, '%Y-%m-%d')
                    days_until = (cal_dt - datetime.now()).days
                    if days_until <= 7:
                        cal_item.setForeground(QBrush(QColor("#F44336")))
                    elif days_until <= 30:
                        cal_item.setForeground(QBrush(QColor("#FF9800")))
                except:
                    pass
            self.devices_table.setItem(i, 8, cal_item)
            
            self.devices_table.setItem(i, 9, QTableWidgetItem(device['warranty_until'] or "N/A"))
        
        self.devices_table.resizeColumnsToContents()
    
    def add_device(self):
        device_name = self.device_name_input.text().strip()
        location = self.device_location_input.text().strip()
        quantity_text = self.device_quantity_input.text().strip()
        
        if not all([device_name, location, quantity_text]):
            QMessageBox.warning(self, "Error", "Please fill in all required fields (*)")
            return
        
        try:
            quantity = int(quantity_text)
            if quantity <= 0:
                QMessageBox.warning(self, "Error", "Quantity must be a positive integer")
                return
        except ValueError:
            QMessageBox.warning(self, "Error", "Please enter a valid integer for quantity")
            return
        
        device_data = {
            'device_code': self.device_code_input.text().strip(),
            'device_name': device_name,
            'device_type': self.device_type_combo.currentText(),
            'manufacturer': self.device_manufacturer_input.text().strip(),
            'model': self.device_model_input.text().strip(),
            'serial_number': self.device_serial_input.text().strip(),
            'location': location,
            'room': self.device_room_input.text().strip(),
            'quantity': quantity
        }
        
        success, message = self.db.add_device(device_data)
        
        if success:
            QMessageBox.information(self, "Success", message)
            self.clear_device_form()
            self.load_devices()
            self.load_monitor_devices()
            self.refresh_dashboard()
        else:
            QMessageBox.warning(self, "Error", message)
    
    def clear_device_form(self):
        self.device_code_input.clear()
        self.device_name_input.clear()
        self.device_type_combo.setCurrentIndex(0)
        self.device_manufacturer_input.clear()
        self.device_model_input.clear()
        self.device_serial_input.clear()
        self.device_location_input.clear()
        self.device_room_input.clear()
        self.device_quantity_input.setText("1")
    
    def calibrate_device(self):
        selected_row = self.devices_table.currentRow()
        if selected_row < 0:
            QMessageBox.warning(self, "Error", "Please select a device first!")
            return
        
        device_code = self.devices_table.item(selected_row, 0).text()
        QMessageBox.information(self, "Calibrate", f"Device {device_code} calibration initiated!")
    
    def set_maintenance(self):
        selected_row = self.devices_table.currentRow()
        if selected_row < 0:
            QMessageBox.warning(self, "Error", "Please select a device first!")
            return
        
        device_code = self.devices_table.item(selected_row, 0).text()
        QMessageBox.information(self, "Maintenance", f"Device {device_code} set to maintenance mode!")
    
    def load_monitor_patients(self):
        self.monitor_patient_combo.clear()
        self.monitor_patient_combo.addItem("Select Patient...", None)
        
        for patient in self.all_patients:
            if patient['status'] != 'Discharged':
                self.monitor_patient_combo.addItem(
                    f"{patient['patient_code']} - {patient['first_name']} {patient['last_name']} ({patient['ward']})",
                    patient['patient_id']
                )
    
    def load_monitor_devices(self):
        self.monitor_device_combo.clear()
        self.monitor_device_combo.addItem("Manual Entry", None)
        
        devices = self.db.get_all_devices()
        for device in devices:
            if device['available_quantity'] > 0:
                self.monitor_device_combo.addItem(
                    f"{device['device_code']} - {device['device_name']}",
                    device['device_id']
                )
    
    def load_recent_readings(self):
        readings = self.db.get_recent_readings(limit=20)
        self.readings_table.setRowCount(len(readings))
        
        for i, reading in enumerate(readings):
            timestamp = reading['timestamp']
            if isinstance(timestamp, str):
                time_str = timestamp[11:16] if ':' in timestamp else timestamp
            else:
                time_str = str(timestamp)[11:16]
            
            self.readings_table.setItem(i, 0, QTableWidgetItem(time_str))
            self.readings_table.setItem(i, 1, QTableWidgetItem(reading['patient_code']))
            
            vital_item = QTableWidgetItem(f"{reading['icon']} {reading['name']}")
            self.readings_table.setItem(i, 2, vital_item)
            
            self.readings_table.setItem(i, 3, QTableWidgetItem(f"{reading['value']} {reading['unit']}"))
            
            status_item = QTableWidgetItem(reading['severity'])
            if reading['severity'] == 'Critical':
                status_item.setForeground(QBrush(QColor("#F44336")))
                status_item.setFont(QFont("Arial", weight=QFont.Weight.Bold))
            elif reading['severity'] == 'Warning':
                status_item.setForeground(QBrush(QColor("#FF9800")))
                status_item.setFont(QFont("Arial", weight=QFont.Weight.Bold))
            else:
                status_item.setForeground(QBrush(QColor("#4CAF50")))
            self.readings_table.setItem(i, 4, status_item)
            
            self.readings_table.setItem(i, 5, QTableWidgetItem(reading['device'] or "Manual"))
            self.readings_table.setItem(i, 6, QTableWidgetItem(reading['note'] or ""))
            
            severity_item = QTableWidgetItem(reading['severity'])
            if reading['severity'] == 'Critical':
                severity_item.setBackground(QBrush(QColor("#F44336")))
                severity_item.setForeground(QBrush(QColor("#FFFFFF")))
            elif reading['severity'] == 'Warning':
                severity_item.setBackground(QBrush(QColor("#FF9800")))
                severity_item.setForeground(QBrush(QColor("#000000")))
            self.readings_table.setItem(i, 7, severity_item)
        
        self.readings_table.resizeColumnsToContents()
    
    def add_vital_reading(self):
        patient_id = self.monitor_patient_combo.currentData()
        vital_id = self.vital_combo.currentData()
        value_text = self.value_input.text().strip()
        device_id = self.monitor_device_combo.currentData()
        note = self.monitor_notes_input.text().strip()
        
        if not patient_id:
            QMessageBox.warning(self, "Error", "Please select a patient")
            return
        
        if not vital_id:
            QMessageBox.warning(self, "Error", "Please select a vital sign")
            return
        
        if not value_text:
            QMessageBox.warning(self, "Error", "Please enter a value")
            return
        
        try:
            value = float(value_text)
            if vital_id == 1:
                if value < 30 or value > 250:
                    QMessageBox.warning(self, "Error", "Heart rate must be between 30-250 bpm")
                    return
            elif vital_id == 2:
                if value < 50 or value > 100:
                    QMessageBox.warning(self, "Error", "SpO2 must be between 50-100%")
                    return
            elif vital_id == 3:
                if value < 30 or value > 45:
                    QMessageBox.warning(self, "Error", "Temperature must be between 30-45°C")
                    return
            elif vital_id == 4 or vital_id == 5:
                if value < 40 or value > 250:
                    QMessageBox.warning(self, "Error", "Blood pressure must be between 40-250 mmHg")
                    return
        except ValueError:
            QMessageBox.warning(self, "Error", "Please enter a valid number")
            return
        
        success, message = self.db.add_vital_reading(patient_id, vital_id, value, device_id, note)
        
        if success:
            QMessageBox.information(self, "Success", message)
            self.value_input.clear()
            self.monitor_notes_input.clear()
            self.load_recent_readings()
            self.load_alarms()
            self.update_alarm_stats()
            self.refresh_dashboard()
        else:
            QMessageBox.warning(self, "Error", message)
    
    def clear_old_readings(self):
        reply = QMessageBox.question(self, "Confirm Clear", 
            "Clear readings older than 7 days?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        
        if reply == QMessageBox.StandardButton.Yes:
            QMessageBox.information(self, "Cleared", "Old readings would be cleared (simulated)")
    
    def load_alarms(self):
        include_resolved = self.alarm_status_filter.currentText() in ["All Alarms", "Resolved"]
        alarms = self.db.get_all_alarms(include_resolved)
        
        severity_filter = self.alarm_severity_filter.currentText()
        if severity_filter != "All":
            if severity_filter == "Critical":
                alarms = [a for a in alarms if 'Critical' in a['alarm_type']]
            else:
                alarms = [a for a in alarms if 'Warning' in a['alarm_type']]
        
        status_filter = self.alarm_status_filter.currentText()
        if status_filter == "Active Alarms":
            alarms = [a for a in alarms if not a['resolved']]
        elif status_filter == "Acknowledged":
            alarms = [a for a in alarms if a['acknowledged'] and not a['resolved']]
        elif status_filter == "Resolved":
            alarms = [a for a in alarms if a['resolved']]
        
        type_filter = self.alarm_type_filter.currentText()
        if type_filter != "All Types":
            alarms = [a for a in alarms if a['alarm_type'] == type_filter]
        
        self.alarms_table.setRowCount(len(alarms))
        
        for i, alarm in enumerate(alarms):
            timestamp = alarm['timestamp']
            if isinstance(timestamp, str):
                time_str = timestamp[11:16] if ':' in timestamp else timestamp
            else:
                time_str = str(timestamp)[11:16]
            
            self.alarms_table.setItem(i, 0, QTableWidgetItem(time_str))
            self.alarms_table.setItem(i, 1, QTableWidgetItem(alarm['patient_name']))
            self.alarms_table.setItem(i, 2, QTableWidgetItem(alarm['room_number']))
            self.alarms_table.setItem(i, 3, QTableWidgetItem(alarm['vital_name']))
            
            value_item = QTableWidgetItem(f"{alarm['value']} {alarm['unit']}")
            if 'Critical' in alarm['alarm_type']:
                value_item.setForeground(QBrush(QColor("#F44336")))
            else:
                value_item.setForeground(QBrush(QColor("#FF9800")))
            self.alarms_table.setItem(i, 4, value_item)
            
            self.alarms_table.setItem(i, 5, QTableWidgetItem(alarm['alarm_type']))
            
            ack_item = QTableWidgetItem("Yes" if alarm['acknowledged'] else "No")
            if alarm['acknowledged']:
                ack_item.setForeground(QBrush(QColor("#4CAF50")))
            else:
                ack_item.setForeground(QBrush(QColor("#F44336")))
            self.alarms_table.setItem(i, 6, ack_item)
            
            res_item = QTableWidgetItem("Yes" if alarm['resolved'] else "No")
            if alarm['resolved']:
                res_item.setForeground(QBrush(QColor("#4CAF50")))
            else:
                res_item.setForeground(QBrush(QColor("#F44336")))
            self.alarms_table.setItem(i, 7, res_item)
            
            from datetime import datetime
            try:
                alarm_time = datetime.strptime(alarm['timestamp'][:19], '%Y-%m-%d %H:%M:%S')
                duration = (datetime.now() - alarm_time).seconds // 60
                duration_text = f"{duration} min"
            except:
                duration_text = "N/A"
            
            duration_item = QTableWidgetItem(duration_text)
            self.alarms_table.setItem(i, 8, duration_item)
            
            action_widget = QWidget()
            action_layout = QHBoxLayout()
            action_layout.setContentsMargins(2, 2, 2, 2)
            
            if not alarm['acknowledged']:
                ack_btn = QPushButton("Ack")
                ack_btn.setFixedSize(50, 25)
                ack_btn.clicked.connect(lambda checked, a=alarm: self.acknowledge_alarm(a['alarm_id']))
                action_layout.addWidget(ack_btn)
            
            if alarm['acknowledged'] and not alarm['resolved']:
                resolve_btn = QPushButton("Resolve")
                resolve_btn.setFixedSize(60, 25)
                resolve_btn.clicked.connect(lambda checked, a=alarm: self.resolve_alarm(a['alarm_id']))
                action_layout.addWidget(resolve_btn)
            
            view_btn = QPushButton("View")
            view_btn.setFixedSize(50, 25)
            view_btn.clicked.connect(lambda checked, a=alarm: self.view_alarm_details(a))
            action_layout.addWidget(view_btn)
            
            action_widget.setLayout(action_layout)
            self.alarms_table.setCellWidget(i, 9, action_widget)
        
        self.alarms_table.resizeColumnsToContents()
    
    def update_alarm_stats(self):
        alarms = self.db.get_all_alarms(include_resolved=False)
        
        critical_count = sum(1 for a in alarms if 'Critical' in a['alarm_type'])
        warning_count = sum(1 for a in alarms if 'Warning' in a['alarm_type'])
        
        text = f"""
        <b>Active Alarms:</b> {len(alarms)}<br>
        • Critical: {critical_count}<br>
        • Warning: {warning_count}<br>
        <br>
        <b>Recent Activity:</b><br>
        • Last 24 hours: {len([a for a in alarms if '2024-' in str(a['timestamp'])])}
        """
        
        self.alarm_stats_label.setText(text)
    
    def acknowledge_alarm(self, alarm_id):
        if self.db.acknowledge_alarm(alarm_id, "System"):
            self.load_alarms()
            self.update_alarm_stats()
            self.refresh_dashboard()
    
    def resolve_alarm(self, alarm_id):
        if self.db.resolve_alarm(alarm_id, "System", "Resolved via GUI"):
            self.load_alarms()
            self.update_alarm_stats()
            self.refresh_dashboard()
    
    def acknowledge_all_alarms(self):
        reply = QMessageBox.question(self, "Confirm", 
            "Acknowledge all active alarms?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        
        if reply == QMessageBox.StandardButton.Yes:
            alarms = self.db.get_all_alarms(include_resolved=False)
            for alarm in alarms:
                if not alarm['acknowledged']:
                    self.db.acknowledge_alarm(alarm['alarm_id'], "System")
            self.load_alarms()
            self.update_alarm_stats()
            self.refresh_dashboard()
            QMessageBox.information(self, "Success", "All alarms acknowledged")
    
    def resolve_all_alarms(self):
        reply = QMessageBox.question(self, "Confirm", 
            "Resolve all acknowledged alarms?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        
        if reply == QMessageBox.StandardButton.Yes:
            alarms = self.db.get_all_alarms(include_resolved=True)
            resolved = 0
            for alarm in alarms:
                if alarm['acknowledged'] and not alarm['resolved']:
                    self.db.resolve_alarm(alarm['alarm_id'], "System", "Batch resolved")
                    resolved += 1
            self.load_alarms()
            self.update_alarm_stats()
            self.refresh_dashboard()
            QMessageBox.information(self, "Success", f"Resolved {resolved} alarms")
    
    def clear_resolved_alarms(self):
        reply = QMessageBox.question(self, "Confirm", 
            "Clear all resolved alarms?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        
        if reply == QMessageBox.StandardButton.Yes:
            QMessageBox.information(self, "Cleared", "Resolved alarms would be cleared (simulated)")
    
    def view_alarm_details(self, alarm):
        from PyQt6.QtWidgets import QDialog
        
        dialog = QDialog(self)
        dialog.setWindowTitle("Alarm Details")
        
        layout = QVBoxLayout()
        
        details = QTextEdit()
        details.setReadOnly(True)
        details.setHtml(f"""
        <div style="font-family: Arial; font-size: 11pt;">
            <h2 style="color: #61affe;">Alarm Details</h2>
            <table style="width: 100%; border-collapse: collapse;">
                <tr><td style="padding: 6px; font-weight: bold; width: 40%;">Patient:</td><td style="padding: 6px;">{alarm['patient_name']}</td></tr>
                <tr><td style="padding: 6px; font-weight: bold;">Room:</td><td style="padding: 6px;">{alarm['room_number']}</td></tr>
                <tr><td style="padding: 6px; font-weight: bold;">Vital Sign:</td><td style="padding: 6px;">{alarm['vital_name']}</td></tr>
                <tr><td style="padding: 6px; font-weight: bold;">Value:</td><td style="padding: 6px;">{alarm['value']} {alarm['unit']}</td></tr>
                <tr><td style="padding: 6px; font-weight: bold;">Alarm Type:</td><td style="padding: 6px;">{alarm['alarm_type']}</td></tr>
                <tr><td style="padding: 6px; font-weight: bold;">Time:</td><td style="padding: 6px;">{alarm['timestamp']}</td></tr>
                <tr><td style="padding: 6px; font-weight: bold;">Acknowledged:</td><td style="padding: 6px;">{"Yes" if alarm['acknowledged'] else "No"}</td></tr>
                <tr><td style="padding: 6px; font-weight: bold;">Resolved:</td><td style="padding: 6px;">{"Yes" if alarm['resolved'] else "No"}</td></tr>
            </table>
        </div>
        """)
        layout.addWidget(details)
        
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(dialog.close)
        layout.addWidget(close_btn)
        
        dialog.setLayout(layout)
        dialog.exec()
    
    def refresh_dashboard(self):
        stats = self.db.get_statistics()
        recent_activity = self.db.get_recent_activity(limit=5)
        
        patient_stats = stats.get('patients', {})
        device_stats = stats.get('devices', {})
        alarm_stats = stats.get('alarms', {})
        reading_stats = stats.get('readings', {})
        
        summary_text = f"""
        <h3 style='color:#61affe;'>📊 System Overview</h3>
        <table style='border-collapse: collapse; color:#f0f0f0;'>
            <tr>
                <td style='padding: 5px;'><b>Total Patients:</b></td>
                <td style='padding: 5px;'>{patient_stats.get('total', 0)}</td>
                <td style='padding: 5px; color: #F44336;'>• Critical: {patient_stats.get('by_status', {}).get('Critical', 0)}</td>
            </tr>
            <tr>
                <td style='padding: 5px;'><b>Total Devices:</b></td>
                <td style='padding: 5px;'>{device_stats.get('total', 0)}</td>
                <td style='padding: 5px; color: #4CAF50;'>• Available: {device_stats.get('available', 0)}</td>
            </tr>
            <tr>
                <td style='padding: 5px;'><b>Active Alarms:</b></td>
                <td style='padding: 5px; color: #F44336;'>{alarm_stats.get('active', 0)}</td>
                <td style='padding: 5px;'>• Acknowledged: {len([a for a in self.db.get_all_alarms() if a['acknowledged']])}</td>
            </tr>
            <tr>
                <td style='padding: 5px;'><b>Vital Readings:</b></td>
                <td style='padding: 5px;'>{reading_stats.get('total', 0)}</td>
                <td style='padding: 5px; color: #FF9800;'>• Abnormal: {reading_stats.get('abnormal', 0)} ({reading_stats.get('percentage', 0):.1f}%)</td>
            </tr>
        </table>
        """
        
        self.summary_label.setText(summary_text)
        
        self.activity_table.setRowCount(len(recent_activity))
        for i, activity in enumerate(recent_activity):
            timestamp = activity['timestamp']
            if isinstance(timestamp, str):
                time_str = timestamp[11:16] if ':' in timestamp else timestamp
            else:
                time_str = str(timestamp)[11:16]
            
            self.activity_table.setItem(i, 0, QTableWidgetItem(time_str))
            self.activity_table.setItem(i, 1, QTableWidgetItem(activity['user_action']))
            self.activity_table.setItem(i, 2, QTableWidgetItem(activity['details'] or ""))
        
        self.activity_table.resizeColumnsToContents()
        
        active_alarms = alarm_stats.get('active', 0)
        critical_patients = patient_stats.get('by_status', {}).get('Critical', 0)
        
        if active_alarms > 0 or critical_patients > 0:
            critical_text = f"""
            <span style='color: #F44336;'><b>⚠️ Attention Required:</b></span><br>
            • {active_alarms} active alarm(s) need attention<br>
            • {critical_patients} critical patient(s) in the system
            """
            self.critical_label.setText(critical_text)
        else:
            self.critical_label.setText("<span style='color: #4CAF50;'>✓ No critical issues detected. System is stable.</span>")
    
    def verify_database(self):
        try:
            conn = sqlite3.connect(DB_NAME)
            cur = conn.cursor()
            
            cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
            tables = cur.fetchall()
            
            info = "<h3 style='color:#61affe;'>🗃️ Database Status</h3><ul style='color:#f0f0f0;'>"
            for table in tables:
                cur.execute(f"SELECT COUNT(*) FROM {table[0]}")
                count = cur.fetchone()[0]
                info += f"<li>{table[0]}: {count} rows</li>"
            info += "</ul>"
            
            from PyQt6.QtWidgets import QDialog
            
            dialog = QDialog(self)
            dialog.setWindowTitle("Database Verification")
            dialog.setMinimumWidth(400)
            
            layout = QVBoxLayout()
            label = QLabel(info)
            label.setStyleSheet("color: #f0f0f0; font-size: 11pt;")
            layout.addWidget(label)
            
            close_btn = QPushButton("Close")
            close_btn.clicked.connect(dialog.close)
            layout.addWidget(close_btn)
            
            dialog.setLayout(layout)
            dialog.exec()
            
            conn.close()
            
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Database error: {str(e)}")
    
    def export_data(self):
        QMessageBox.information(self, "Export", "Export feature would save all data to CSV files")
    
    def backup_database(self):
        import shutil
        import time
        
        backup_name = f"hospital_backup_{int(time.time())}.db"
        shutil.copy2(DB_NAME, backup_name)
        
        QMessageBox.information(self, "Backup", f"Database backed up as: {backup_name}")
    
    def reset_database(self):
        reply = QMessageBox.question(
            self, "Confirm Reset",
            "Are you sure you want to reset the database? This will delete all data!",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            try:
                if os.path.exists(DB_NAME):
                    os.remove(DB_NAME)
                    self.db = HospitalDatabase()
                    self.load_patients()
                    self.load_devices()
                    self.load_monitor_patients()
                    self.load_monitor_devices()
                    self.load_recent_readings()
                    self.load_alarms()
                    self.refresh_dashboard()
                    QMessageBox.information(self, "Success", "Database reset successfully!")
            except Exception as e:
                QMessageBox.warning(self, "Error", f"Failed to reset database: {str(e)}")
    
    def auto_refresh(self):
        try:
            current_tab = self.tabs.currentIndex()
            
            if current_tab == 0:
                self.load_patients()
                self.update_quick_stats()
            elif current_tab == 1:
                self.load_devices()
            elif current_tab == 2:
                self.load_recent_readings()
            elif current_tab == 3:
                self.load_alarms()
                self.update_alarm_stats()
            elif current_tab == 4:
                self.refresh_dashboard()
            
            current_time = datetime.now().strftime("%H:%M:%S")
            self.statusBar().showMessage(f"Enhanced System | Auto-refresh ON | Last update: {current_time}")
            
        except Exception as e:
            print(f"Auto-refresh error: {e}")

def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    
    window = HospitalSystemGUI()
    window.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    print("=" * 70)
    print("🏥 ENHANCED HOSPITAL PATIENT & DEVICE MANAGEMENT SYSTEM")
    print("ENHANCED VERSION - Added device management, alarms, and monitoring")
    print("=" * 70)
    print("Starting enhanced application...")
    print("\n✅ Database will be created with comprehensive features:")
    print("   • Patient management with enhanced details")
    print("   • Device inventory with tracking")
    print("   • Vital signs monitoring with alarms")
    print("   • Alarm management system")
    print("   • Dashboard with real-time statistics")
    print("\n⚠️  System features auto-refresh every 10 seconds")
    main()