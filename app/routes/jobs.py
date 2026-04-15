from datetime import datetime
from flask import Blueprint, jsonify, redirect, render_template, request, url_for, flash, current_app
from flask_login import current_user, login_required
from .. import db
from ..forms import JobForm
from ..models import Customer, History, ServiceJob, User
from ..export_utils import export_rows
from ..utils import add_history, apply_datetime_range, next_code, role_required, format_dt_date, format_dt_time

jobs_bp = Blueprint('jobs', __name__, url_prefix='/jobs')
JOB_STATUSES = ['Pending','Progress','Waiting Cus Confi','Hold to HO','Hold in HO','Waiting for Rm','Ready','Ready Return','Delivered']


def parse_optional_float(value):
    value = (value or '').strip()
    if not value:
        return None
    try:
        return float(value)
    except Exception:
        return None


def next_job_code():
    return next_code('JC', [j[0] for j in db.session.query(ServiceJob.job_card_number).all()])


def fill_choices(form):
    users = User.query.filter_by(is_active_user=True).order_by(User.name).all()
    form.assigned_user_id.choices = [(0, 'Auto assign')] + [(u.id, f'{u.name} ({u.role})') for u in users]
    if hasattr(form, 'delivered_by_id'):
        form.delivered_by_id.choices = [(0, 'Select engineer')] + [(u.id, u.name) for u in users]


def auto_assign_user():
    users = User.query.filter_by(is_active_user=True).order_by(User.name).all()
    if not users:
        return None
    ranked = []
    for u in users:
        open_jobs = ServiceJob.query.filter_by(assigned_user_id=u.id).filter(ServiceJob.service_status != 'Delivered').count()
        ranked.append((open_jobs, u.id))
    ranked.sort()
    return ranked[0][1]


def sync_delivery_fields(job, delivered_date_value=None, delivered_by_id=None, received_condition=None):
    if job.service_status == 'Delivered':
        if delivered_date_value:
            job.delivered_date = datetime.combine(delivered_date_value, datetime.min.time())
        elif not job.delivered_date:
            job.delivered_date = datetime.utcnow()
        if delivered_by_id:
            job.delivered_by_id = delivered_by_id
        if received_condition is not None:
            job.customer_received_condition = received_condition or None
    else:
        if delivered_date_value:
            job.delivered_date = datetime.combine(delivered_date_value, datetime.min.time())
        if delivered_by_id:
            job.delivered_by_id = delivered_by_id
        if received_condition is not None:
            job.customer_received_condition = received_condition or None


def find_or_create_customer_from_values(customer_type, customer_name, company_name, phone, email, address):
    customer_name = (customer_name or '').strip()
    company_name = (company_name or '').strip() if customer_type == 'Company' else ''
    phone = (phone or '').strip()
    email = (email or '').strip()
    address = (address or '').strip()

    existing = None
    if customer_type == 'Company' and company_name:
        existing = Customer.query.filter(Customer.company_name.ilike(company_name)).first()
    if not existing and customer_name and phone:
        existing = Customer.query.filter(Customer.name.ilike(customer_name), Customer.phone == phone).first()
    if not existing and customer_name:
        existing = Customer.query.filter(Customer.name.ilike(customer_name)).first()
    if not existing and company_name:
        existing = Customer.query.filter(Customer.company_name.ilike(company_name)).first()

    if existing:
        if customer_name:
            existing.name = customer_name
        if company_name:
            existing.company_name = company_name
        if phone:
            existing.phone = phone
        if email:
            existing.email = email
        if address:
            existing.address = address
        existing.customer_type = customer_type or existing.customer_type
        return existing

    customer = Customer(
        customer_code=next_code('CUS', [c[0] for c in db.session.query(Customer.customer_code).all()], year=''),
        name=customer_name or company_name or 'Customer',
        company_name=company_name,
        phone=phone or '-',
        email=email or '',
        address=address or '',
        customer_type=customer_type or 'Walk-in',
    )
    db.session.add(customer)
    db.session.flush()
    return customer


@jobs_bp.route('/')
@login_required
def list_jobs():
    q = ServiceJob.query.filter(ServiceJob.service_status != 'Delivered')
    status = request.args.get('status','').strip()
    if status:
        q = q.filter(ServiceJob.service_status == status)
    q = apply_datetime_range(q, ServiceJob)
    jobs = q.order_by(ServiceJob.id.desc()).all()
    users = User.query.filter_by(is_active_user=True).order_by(User.name).all()
    return render_template('jobs/list.html', jobs=jobs, status_options=JOB_STATUSES, users=users)


@jobs_bp.route('/database')
@login_required
def archive_jobs():
    q = ServiceJob.query.filter_by(service_status='Delivered')
    jobs = q.order_by(ServiceJob.id.desc()).all()
    users = User.query.filter_by(is_active_user=True).order_by(User.name).all()
    return render_template('jobs/archive.html', jobs=jobs, status_options=JOB_STATUSES, users=users)



@jobs_bp.route('/new', methods=['GET','POST'])
@login_required
@role_required('Admin')
def create_job():
    form = JobForm(meta={'csrf': False})
    fill_choices(form)
    if request.method == 'POST':
        try:
            customer_type = (request.form.get('customer_type') or 'Walk-in').strip() or 'Walk-in'
            customer_lookup = (request.form.get('customer_lookup') or '').strip()
            company_name = (request.form.get('company_name') or '').strip()
            phone = (request.form.get('phone') or '').strip()
            email = (request.form.get('email') or '').strip()
            address = (request.form.get('address') or '').strip()
            description = (request.form.get('problem_reported') or '').strip()
            if not (customer_lookup or company_name):
                flash('Customer or company is required.', 'danger')
                return render_template('jobs/form.html', form=form, title='Add Job Card')
            if not description:
                flash('Description is required.', 'danger')
                return render_template('jobs/form.html', form=form, title='Add Job Card')
            if customer_type == 'Company' and not company_name:
                company_name = customer_lookup
            if customer_type != 'Company' and not customer_lookup:
                customer_lookup = company_name

            customer = find_or_create_customer_from_values(customer_type, customer_lookup, company_name, phone, email, address)

            delivered_raw = (request.form.get('delivered_date') or '').strip()
            delivered_date_value = None
            if delivered_raw:
                try:
                    delivered_date_value = datetime.fromisoformat(delivered_raw).date()
                except Exception:
                    delivered_date_value = None

            assigned_raw = (request.form.get('assigned_user_id') or '').strip()
            assigned_user_id = int(assigned_raw) if assigned_raw.isdigit() and int(assigned_raw) > 0 else auto_assign_user()

            status_value = (request.form.get('service_status') or 'Pending').strip() or 'Pending'
            if status_value not in JOB_STATUSES:
                status_value = 'Pending'

            job = ServiceJob(
                job_card_number=next_job_code(),
                customer_id=customer.id,
                phone=phone or customer.phone or '',
                device_type=(request.form.get('device_type') or '').strip(),
                brand=(request.form.get('brand') or '').strip(),
                model=(request.form.get('model') or '').strip(),
                serial_number=(request.form.get('serial_number') or '').strip(),
                accessories_received=(request.form.get('accessories_received') or '').strip(),
                physical_condition=(request.form.get('physical_condition') or '').strip(),
                problem_reported=description,
                priority=((request.form.get('priority') or 'Medium').strip() or 'Medium'),
                estimated_cost=parse_optional_float(request.form.get('estimated_cost')),
                spare_parts_used=(request.form.get('spare_parts_used') or '').strip(),
                assigned_user_id=assigned_user_id,
                service_status=status_value,
                antivirus_required=((request.form.get('antivirus_required') or 'No').strip() or 'No'),
                device_password=(request.form.get('device_password') or '').strip(),
            )
            sync_delivery_fields(job, delivered_date_value, None, None)
            db.session.add(job)
            db.session.commit()

            try:
                add_history(db, History, 'job', job.id, job.service_status, 'Job created | WhatsApp template prepared', current_user.id)
                db.session.commit()
            except Exception:
                db.session.rollback()

            flash('Job card created successfully.', 'success')
            return redirect(url_for('jobs.list_jobs'))
        except Exception as exc:
            current_app.logger.exception('Job card save failed: %s', exc)
            db.session.rollback()
            flash('Unable to save job card right now. Please try again once.', 'danger')
    return render_template('jobs/form.html', form=form, title='Add Job Card')

@jobs_bp.route('/<int:job_id>/edit', methods=['GET','POST'])


@login_required
@role_required('Admin')
def edit_job(job_id):
    job = db.session.get(ServiceJob, job_id)
    form = JobForm(obj=job, meta={'csrf': False})
    fill_choices(form)
    if request.method == 'GET':
        customer = job.customer
        form.customer_type.data = customer.customer_type if customer else 'Walk-in'
        form.customer_lookup.data = customer.name if customer else ''
        form.company_name.data = customer.company_name if customer else ''
        form.phone.data = job.phone or (customer.phone if customer else '')
        form.email.data = customer.email if customer else ''
        form.address.data = customer.address if customer else ''
        form.assigned_user_id.data = job.assigned_user_id or 0
        form.antivirus_required.data = job.antivirus_required or 'No'
        form.device_password.data = job.device_password or ''
        form.delivered_date.data = job.delivered_date.date() if job.delivered_date else None
    if request.method == 'POST':
        customer_type = (request.form.get('customer_type') or 'Walk-in').strip()
        customer_lookup = (request.form.get('customer_lookup') or '').strip()
        company_name = (request.form.get('company_name') or '').strip()
        phone = (request.form.get('phone') or '').strip()
        email = (request.form.get('email') or '').strip()
        address = (request.form.get('address') or '').strip()
        description = (request.form.get('problem_reported') or '').strip()
        if not (customer_lookup or company_name) or not description:
            flash('Please check these fields: Customer/Company and Description', 'danger')
            return render_template('jobs/form.html', form=form, title='Edit Job Card')
        try:
            if customer_type == 'Company' and not company_name:
                company_name = customer_lookup
            if customer_type != 'Company' and not customer_lookup:
                customer_lookup = company_name
            customer = find_or_create_customer_from_values(customer_type, customer_lookup, company_name, phone, email, address)
            old_status = job.service_status
            delivered_raw = (request.form.get('delivered_date') or '').strip()
            delivered_date_value = None
            if delivered_raw:
                try:
                    delivered_date_value = datetime.fromisoformat(delivered_raw).date()
                except Exception:
                    delivered_date_value = None
            assigned_raw = (request.form.get('assigned_user_id') or '').strip()
            assigned_user_id = int(assigned_raw) if assigned_raw.isdigit() and int(assigned_raw) > 0 else None
            status_value = (request.form.get('service_status') or 'Pending').strip()
            if status_value not in JOB_STATUSES:
                status_value = 'Pending'
            job.customer_id = customer.id
            job.phone = phone or customer.phone or ''
            job.device_type = (request.form.get('device_type') or '').strip()
            job.brand = (request.form.get('brand') or '').strip()
            job.model = (request.form.get('model') or '').strip()
            job.serial_number = (request.form.get('serial_number') or '').strip()
            job.accessories_received = (request.form.get('accessories_received') or '').strip()
            job.physical_condition = (request.form.get('physical_condition') or '').strip()
            job.problem_reported = description
            job.priority = ((request.form.get('priority') or 'Medium').strip() or 'Medium')
            job.estimated_cost = parse_optional_float(request.form.get('estimated_cost'))
            job.spare_parts_used = (request.form.get('spare_parts_used') or '').strip()
            job.assigned_user_id = assigned_user_id
            job.service_status = status_value
            job.antivirus_required = (request.form.get('antivirus_required') or 'No').strip() or 'No'
            job.device_password = (request.form.get('device_password') or '').strip()
            sync_delivery_fields(job, delivered_date_value, None, None)
            db.session.commit()
            try:
                note = 'Job updated' if old_status == job.service_status else f'Status changed from {old_status} to {job.service_status}'
                add_history(db, History, 'job', job.id, job.service_status, note, current_user.id)
                db.session.commit()
            except Exception:
                db.session.rollback()
            flash('Job card updated successfully.', 'success')
            return redirect(url_for('jobs.list_jobs'))
        except Exception as exc:
            current_app.logger.exception('Job card update failed: %s', exc)
            db.session.rollback()
            flash('Unable to update job card right now. Please try again once.', 'danger')
    return render_template('jobs/form.html', form=form, title='Edit Job Card')




@jobs_bp.route('/<int:job_id>/edit-lite', methods=['POST'])
@login_required
def edit_job_lite(job_id):
    job = db.session.get(ServiceJob, job_id)
    if not job:
        return redirect(url_for('jobs.list_jobs'))
    job.problem_reported = (request.form.get('problem_reported') or '').strip()
    job.assigned_user_id = int(request.form.get('assigned_user_id')) if (request.form.get('assigned_user_id') or '').strip() else None
    job.device_password = (request.form.get('device_password') or '').strip()
    job.spare_parts_used = (request.form.get('spare_parts_used') or '').strip()
    add_history(db, History, 'job', job.id, job.service_status, 'Job details edited', current_user.id)
    db.session.commit()
    destination = 'jobs.archive_jobs' if request.args.get('archive') == '1' else 'jobs.list_jobs'
    return redirect(url_for(destination, status=request.args.get('status',''), start_date=request.args.get('start_date',''), end_date=request.args.get('end_date','')))

@jobs_bp.route('/<int:job_id>/quick-update', methods=['POST'])
@login_required
def quick_update(job_id):
    job = db.session.get(ServiceJob, job_id)
    old_status = job.service_status
    new_status = request.form.get('service_status', '').strip()
    if new_status in JOB_STATUSES:
        job.service_status = new_status
        sync_delivery_fields(job)
    note = f'Status changed from {old_status} to {job.service_status}' if old_status != job.service_status else 'Quick update'
    add_history(db, History, 'job', job.id, job.service_status, note, current_user.id)
    db.session.commit()
    destination = 'jobs.archive_jobs' if request.args.get('archive') == '1' else 'jobs.list_jobs'
    return redirect(url_for(destination, status=request.args.get('status',''), start_date=request.args.get('start_date',''), end_date=request.args.get('end_date','')))


@jobs_bp.route('/<int:job_id>')
@login_required
def view_job(job_id):
    job = db.session.get(ServiceJob, job_id)
    history = History.query.filter_by(entity_type='job', entity_id=job.id).order_by(History.id.desc()).all()
    if request.args.get('print') == '1':
        customer_name = (job.customer.name or '').strip() if job.customer else ''
        greeting = f"Hello {customer_name}," if customer_name else "Hello Customer,"
        wa_message = "\\n\\n".join([
            greeting,
            "Your device has been received successfully by ARION IT SOLUTIONS for service.",
            f"Job Card No: {job.job_card_number}",
            f"Current Status: {job.service_status or 'Pending'}",
            "We will notify you once your device is ready for delivery.\\n\\nLaptop • Desktop • Networking • Outlook • CCTV Support\\n– ARION IT SOLUTIONS"
        ])
        return render_template('jobs/print.html', job=job, history=history, wa_message=wa_message, fmt_date_ist=format_dt_date, fmt_time_ist=format_dt_time)
    return render_template('jobs/detail.html', job=job, history=history)


@jobs_bp.route('/export')
@login_required
def export_jobs():
    jobs = ServiceJob.query.order_by(ServiceJob.id.desc()).all()
    rows = [(j.job_card_number, j.customer.name if j.customer else '', j.customer.company_name if j.customer and j.customer.company_name else '', j.phone or '', j.device_type or '', j.brand or '', j.model or '', j.problem_reported or '', j.priority or '', j.service_status or '', j.assigned_user.name if j.assigned_user else '', j.estimated_cost if j.estimated_cost is not None else '') for j in jobs]
    return export_rows('job_cards.xlsx', 'Job Cards', ['JC No','Customer','Company','Phone','Device','Brand','Model','Description','Priority','Status','Assigned To','Estimated Cost'], rows)
