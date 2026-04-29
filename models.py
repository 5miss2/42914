from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin

db = SQLAlchemy()

class User(db.Model, UserMixin):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    role = db.Column(db.String(20), default='staff')
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def __repr__(self):
        return f'<User {self.username}>'

class Vaccine(db.Model):
    __tablename__ = 'vaccines'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    manufacturer = db.Column(db.String(100), nullable=False)
    type = db.Column(db.String(50), nullable=False)
    doses_required = db.Column(db.Integer, default=1)
    interval_days = db.Column(db.Integer, default=0)
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    inventories = db.relationship('Inventory', backref='vaccine', lazy=True)
    appointments = db.relationship('Appointment', backref='vaccine', lazy=True)
    vaccination_records = db.relationship('VaccinationRecord', backref='vaccine', lazy=True)
    reminders = db.relationship('Reminder', backref='vaccine', lazy=True)
    
    def __repr__(self):
        return f'<Vaccine {self.name}>'

class Inventory(db.Model):
    __tablename__ = 'inventory'
    
    id = db.Column(db.Integer, primary_key=True)
    vaccine_id = db.Column(db.Integer, db.ForeignKey('vaccines.id'), nullable=False)
    batch_number = db.Column(db.String(50), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    available_quantity = db.Column(db.Integer, nullable=False)
    expiration_date = db.Column(db.DateTime, nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<Inventory {self.batch_number}>'

class Appointment(db.Model):
    __tablename__ = 'appointments'
    
    id = db.Column(db.Integer, primary_key=True)
    patient_name = db.Column(db.String(100), nullable=False)
    id_card = db.Column(db.String(20), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    vaccine_id = db.Column(db.Integer, db.ForeignKey('vaccines.id'), nullable=False)
    appointment_date = db.Column(db.DateTime, nullable=False)
    time_slot = db.Column(db.String(20), nullable=False)
    dose_number = db.Column(db.Integer, default=1)
    status = db.Column(db.String(20), default='pending')
    vaccination_time = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<Appointment {self.patient_name}>'

class VaccinationRecord(db.Model):
    __tablename__ = 'vaccination_records'
    
    id = db.Column(db.Integer, primary_key=True)
    patient_name = db.Column(db.String(100), nullable=False)
    id_card = db.Column(db.String(20), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    vaccine_id = db.Column(db.Integer, db.ForeignKey('vaccines.id'), nullable=False)
    batch_number = db.Column(db.String(50), nullable=False)
    dose_number = db.Column(db.Integer, default=1)
    vaccination_time = db.Column(db.DateTime, nullable=False)
    administrator_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    site = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    observation_records = db.relationship('ObservationRecord', backref='vaccination_record', lazy=True)
    
    def __repr__(self):
        return f'<VaccinationRecord {self.patient_name}>'

class ObservationRecord(db.Model):
    __tablename__ = 'observation_records'
    
    id = db.Column(db.Integer, primary_key=True)
    vaccination_record_id = db.Column(db.Integer, db.ForeignKey('vaccination_records.id'), nullable=False)
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=False)
    actual_end_time = db.Column(db.DateTime)
    status = db.Column(db.String(20), default='ongoing')
    has_reaction = db.Column(db.Boolean, default=False)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<ObservationRecord {self.id}>'

class AdverseReaction(db.Model):
    __tablename__ = 'adverse_reactions'
    
    id = db.Column(db.Integer, primary_key=True)
    patient_name = db.Column(db.String(100), nullable=False)
    id_card = db.Column(db.String(20), nullable=False)
    phone = db.Column(db.String(20))
    vaccine_name = db.Column(db.String(100), nullable=False)
    batch_number = db.Column(db.String(50))
    vaccination_date = db.Column(db.DateTime)
    reaction_type = db.Column(db.String(100), nullable=False)
    severity = db.Column(db.String(20), nullable=False)
    description = db.Column(db.Text, nullable=False)
    onset_time = db.Column(db.DateTime, nullable=False)
    treatment = db.Column(db.Text)
    outcome = db.Column(db.String(100))
    reporter_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    report_time = db.Column(db.DateTime, default=datetime.utcnow)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<AdverseReaction {self.patient_name}>'

class Reminder(db.Model):
    __tablename__ = 'reminders'
    
    id = db.Column(db.Integer, primary_key=True)
    patient_name = db.Column(db.String(100), nullable=False)
    id_card = db.Column(db.String(20), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    vaccine_id = db.Column(db.Integer, db.ForeignKey('vaccines.id'), nullable=False)
    next_dose_number = db.Column(db.Integer, nullable=False)
    reminder_date = db.Column(db.DateTime, nullable=False)
    is_sent = db.Column(db.Boolean, default=False)
    sent_time = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<Reminder {self.patient_name}>'
