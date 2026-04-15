from datetime import datetime, date
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from . import db


class TimestampMixin:
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class User(UserMixin, TimestampMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    emp_id = db.Column(db.String(30), unique=True, nullable=False)
    role = db.Column(db.String(50), default='Staff', nullable=False)
    phone = db.Column(db.String(20))
    skills = db.Column(db.Text)
    is_active_user = db.Column(db.Boolean, default=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Customer(TimestampMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    customer_code = db.Column(db.String(30), unique=True, nullable=False)
    name = db.Column(db.String(120), nullable=False)
    company_name = db.Column(db.String(120))
    phone = db.Column(db.String(20), nullable=False)
    email = db.Column(db.String(120))
    address = db.Column(db.Text)
    gst = db.Column(db.String(30))
    customer_type = db.Column(db.String(30), default='Walk-in')
    notes = db.Column(db.Text)


class Enquiry(TimestampMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    enquiry_code = db.Column(db.String(30), unique=True, nullable=False)
    enquiry_date = db.Column(db.Date, default=date.today)
    customer_name = db.Column(db.String(120), nullable=False)
    company_name = db.Column(db.String(120))
    phone = db.Column(db.String(20), nullable=False)
    alternate_number = db.Column(db.String(20))
    email = db.Column(db.String(120))
    address = db.Column(db.Text)
    problem_description = db.Column(db.Text)
    priority = db.Column(db.String(30), default='Medium')
    follow_up_date = db.Column(db.Date)
    status = db.Column(db.String(50), default='New')
    notes = db.Column(db.Text)


class Ticket(TimestampMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    ticket_number = db.Column(db.String(30), unique=True, nullable=False)
    complaint_date = db.Column(db.DateTime, default=datetime.utcnow)
    issue_started = db.Column(db.Date)
    customer_id = db.Column(db.Integer, db.ForeignKey('customer.id'))
    phone = db.Column(db.String(20))
    complaint_type = db.Column(db.String(80))
    complaint_description = db.Column(db.Text)
    service_category = db.Column(db.String(80))
    priority = db.Column(db.String(30), default='Medium')
    assigned_user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    expected_resolution_date = db.Column(db.Date)
    status = db.Column(db.String(50), default='Open')
    internal_notes = db.Column(db.Text)
    customer_remarks = db.Column(db.Text)
    resolution_summary = db.Column(db.Text)
    closed_date = db.Column(db.Date)

    customer = db.relationship('Customer')
    assigned_user = db.relationship('User')


class ServiceJob(TimestampMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    job_card_number = db.Column(db.String(30), unique=True, nullable=False)
    intake_date = db.Column(db.Date, default=date.today)
    customer_id = db.Column(db.Integer, db.ForeignKey('customer.id'))
    phone = db.Column(db.String(20))
    device_type = db.Column(db.String(80))
    brand = db.Column(db.String(80))
    model = db.Column(db.String(80))
    serial_number = db.Column(db.String(80))
    accessories_received = db.Column(db.Text)
    physical_condition = db.Column(db.Text)
    problem_reported = db.Column(db.Text)
    priority = db.Column(db.String(30), default='Medium')
    diagnosis_details = db.Column(db.Text)
    estimated_cost = db.Column(db.Float, default=0.0)
    total_price = db.Column(db.Float)
    approval_status = db.Column(db.String(30), default='Pending')
    spare_parts_used = db.Column(db.Text)
    assigned_user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    service_status = db.Column(db.String(50), default='Pending')
    warranty_period = db.Column(db.String(50))
    final_remarks = db.Column(db.Text)
    antivirus_required = db.Column(db.String(10), default='No')
    device_password = db.Column(db.String(120))
    inspection_charge = db.Column(db.Float)
    estimated_repair_cost = db.Column(db.Float)
    customer_approval = db.Column(db.String(20), default='Pending')
    final_amount = db.Column(db.Float)
    delivered_date = db.Column(db.DateTime)
    delivered_by_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    customer_received_condition = db.Column(db.String(10))

    customer = db.relationship('Customer')
    assigned_user = db.relationship('User', foreign_keys=[assigned_user_id])
    delivered_by = db.relationship('User', foreign_keys=[delivered_by_id])


class History(TimestampMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    entity_type = db.Column(db.String(30), nullable=False)
    entity_id = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(50), nullable=False)
    note = db.Column(db.Text)
    updated_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    user = db.relationship('User')
