
import os
from datetime import timedelta
from flask import Flask, request, redirect, url_for
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
from werkzeug.middleware.proxy_fix import ProxyFix


db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = 'auth.login'
login_manager.login_message = ''
login_manager.login_message_category = 'warning'




def ensure_sqlite_columns(app):
    from sqlalchemy import text as sql_text
    column_specs = {
        'customer': {
            'company_name': 'TEXT', 'email': 'TEXT', 'address': 'TEXT', 'gst': 'TEXT',
            'customer_type': "VARCHAR(30) DEFAULT 'Walk-in'", 'notes': 'TEXT', 'created_at': 'DATETIME', 'updated_at': 'DATETIME'
        },
        'ticket': {
            'issue_started': 'DATE', 'customer_id': 'INTEGER', 'phone': 'VARCHAR(20)', 'complaint_type': 'VARCHAR(80)',
            'complaint_description': 'TEXT', 'service_category': 'VARCHAR(80)', 'priority': "VARCHAR(30) DEFAULT 'Medium'",
            'assigned_user_id': 'INTEGER', 'expected_resolution_date': 'DATE', 'internal_notes': 'TEXT',
            'customer_remarks': 'TEXT', 'resolution_summary': 'TEXT', 'closed_date': 'DATE', 'created_at': 'DATETIME', 'updated_at': 'DATETIME'
        },
        'service_job': {
            'phone': 'VARCHAR(20)', 'brand': 'VARCHAR(80)', 'model': 'VARCHAR(80)', 'serial_number': 'VARCHAR(80)',
            'accessories_received': 'TEXT', 'physical_condition': 'TEXT', 'priority': "VARCHAR(30) DEFAULT 'Medium'",
            'diagnosis_details': 'TEXT', 'estimated_cost': 'FLOAT', 'total_price': 'FLOAT', 'approval_status': 'VARCHAR(30)', 'spare_parts_used': 'TEXT',
            'assigned_user_id': 'INTEGER', 'warranty_period': 'VARCHAR(50)', 'final_remarks': 'TEXT', 'antivirus_required': 'VARCHAR(10)',
            'device_password': 'VARCHAR(120)', 'inspection_charge': 'FLOAT', 'estimated_repair_cost': 'FLOAT',
            'customer_approval': "VARCHAR(20) DEFAULT 'Pending'", 'final_amount': 'FLOAT', 'delivered_date': 'DATETIME',
            'delivered_by_id': 'INTEGER', 'customer_received_condition': 'VARCHAR(10)', 'created_at': 'DATETIME', 'updated_at': 'DATETIME'
        },
        'user': {
            'emp_id': 'VARCHAR(30)', 'phone': 'VARCHAR(20)', 'skills': 'TEXT', 'is_active_user': 'BOOLEAN DEFAULT 1', 'created_at': 'DATETIME', 'updated_at': 'DATETIME'
        },
        'enquiry': {
            'company_name': 'VARCHAR(120)', 'alternate_number': 'VARCHAR(20)', 'email': 'VARCHAR(120)', 'address': 'TEXT',
            'problem_description': 'TEXT', 'priority': 'VARCHAR(30)', 'follow_up_date': 'DATE', 'notes': 'TEXT', 'created_at': 'DATETIME', 'updated_at': 'DATETIME'
        },
        'history': {'created_at': 'DATETIME', 'updated_at': 'DATETIME'}
    }
    with app.app_context():
        engine = db.engine
        if engine.dialect.name != 'sqlite':
            return
        with engine.begin() as conn:
            for table, specs in column_specs.items():
                existing = {row[1] for row in conn.execute(sql_text(f'PRAGMA table_info({table})')).fetchall()}
                for col, typ in specs.items():
                    if col not in existing:
                        conn.execute(sql_text(f'ALTER TABLE {table} ADD COLUMN {col} {typ}'))


def create_app():
    app = Flask(__name__, instance_relative_config=True)
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', "Krsna'setrnl")
    app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'sqlite:///arion.db')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SESSION_COOKIE_HTTPONLY'] = True
    app.config['REMEMBER_COOKIE_HTTPONLY'] = True
    app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
    app.config['REMEMBER_COOKIE_SAMESITE'] = 'Lax'
    app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=12)
    secure_cookies = os.getenv('COOKIE_SECURE', '0') == '1'
    app.config['SESSION_COOKIE_SECURE'] = secure_cookies
    app.config['REMEMBER_COOKIE_SECURE'] = secure_cookies
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

    db.init_app(app)
    login_manager.init_app(app)

    from .models import User

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    from .routes.auth import auth_bp
    from .routes.dashboard import dashboard_bp
    from .routes.customers import customers_bp
    from .routes.enquiries import enquiries_bp
    from .routes.jobs import jobs_bp
    from .routes.tickets import tickets_bp
    from .routes.staff import staff_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(customers_bp)
    app.register_blueprint(enquiries_bp)
    app.register_blueprint(jobs_bp)
    app.register_blueprint(tickets_bp)
    app.register_blueprint(staff_bp)

    from .utils import format_dt_date, format_dt_time, status_color
    app.jinja_env.globals['status_color'] = status_color
    app.jinja_env.globals['fmt_date_ist'] = format_dt_date
    app.jinja_env.globals['fmt_time_ist'] = format_dt_time

    with app.app_context():
        db.create_all()
        ensure_sqlite_columns(app)
        from .seed import seed_data
        seed_data()

    @app.before_request
    def require_initial_admin_setup():
        from .models import User
        allowed = {'auth.setup_admin', 'tickets.raise_complaint', 'static'}
        if request.endpoint in allowed or (request.endpoint and request.endpoint.startswith('static')):
            return None
        try:
            user_count = User.query.count()
        except Exception:
            return None
        if user_count == 0 and request.endpoint != 'auth.setup_admin':
            return redirect(url_for('auth.setup_admin'))
        return None

    return app
