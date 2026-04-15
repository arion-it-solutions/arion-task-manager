from datetime import datetime
from flask import Blueprint, redirect, render_template, request, url_for, flash, current_app
from flask_login import current_user, login_required
from .. import db
from ..forms import EnquiryForm
from ..models import Enquiry, History
from ..export_utils import export_rows
from ..utils import add_history, next_code, role_required

enquiries_bp = Blueprint('enquiries', __name__, url_prefix='/enquiries')

@enquiries_bp.route('/')
@login_required
def list_enquiries():
    q = Enquiry.query
    search = request.args.get('search','').strip()
    status = request.args.get('status','')
    priority = request.args.get('priority','')
    if search:
        q = q.filter((Enquiry.customer_name.ilike(f'%{search}%')) | (Enquiry.email.ilike(f'%{search}%')) | (Enquiry.phone.ilike(f'%{search}%')))
    if status:
        q = q.filter(Enquiry.status == status)
    if priority:
        q = q.filter(Enquiry.priority == priority)
    return render_template('enquiries/list.html', enquiries=q.order_by(Enquiry.id.desc()).all())

@enquiries_bp.route('/new', methods=['GET','POST'])
@login_required
@role_required('Admin')
def create_enquiry():
    form = EnquiryForm(meta={'csrf': False})
    if request.method == 'POST':
        customer_name = (request.form.get('customer_name') or '').strip()
        phone = (request.form.get('phone') or '').strip()
        if not customer_name or not phone:
            flash('Customer name and phone are required.', 'danger')
            return render_template('enquiries/form.html', form=form, title='New Enquiry')
        try:
            follow_up_raw = (request.form.get('follow_up_date') or '').strip()
            follow_up_date = None
            if follow_up_raw:
                try:
                    follow_up_date = datetime.fromisoformat(follow_up_raw).date()
                except Exception:
                    follow_up_date = None
            e = Enquiry(
                enquiry_code=next_code('ENQ', [x[0] for x in db.session.query(Enquiry.enquiry_code).all()], year=''),
                customer_name=customer_name,
                company_name=(request.form.get('company_name') or '').strip(),
                phone=phone,
                alternate_number=(request.form.get('alternate_number') or '').strip(),
                email=(request.form.get('email') or '').strip(),
                address=(request.form.get('address') or '').strip(),
                problem_description=(request.form.get('description') or '').strip(),
                priority=(request.form.get('priority') or 'Medium').strip() or 'Medium',
                follow_up_date=follow_up_date,
                status=(request.form.get('status') or 'New').strip() or 'New',
                notes=(request.form.get('notes') or '').strip(),
            )
            db.session.add(e)
            db.session.commit()
            try:
                add_history(db, History, 'enquiry', e.id, e.status, 'Enquiry created', current_user.id)
                db.session.commit()
            except Exception:
                db.session.rollback()
            flash('Enquiry saved successfully.', 'success')
            return redirect(url_for('enquiries.list_enquiries'))
        except Exception as exc:
            current_app.logger.exception('Enquiry save failed: %s', exc)
            db.session.rollback()
            flash('Unable to save enquiry right now. Please try again once.', 'danger')
    return render_template('enquiries/form.html', form=form, title='New Enquiry')

@enquiries_bp.route('/<int:enquiry_id>/edit', methods=['GET','POST'])
@login_required
@role_required('Admin')
def edit_enquiry(enquiry_id):
    e = db.session.get(Enquiry, enquiry_id)
    form = EnquiryForm(customer_name=e.customer_name, company_name=e.company_name, phone=e.phone, alternate_number=e.alternate_number, email=e.email, address=e.address, description=e.problem_description, priority=e.priority, follow_up_date=e.follow_up_date, status=e.status, notes=e.notes)
    if request.method == 'POST':
        customer_name = (request.form.get('customer_name') or '').strip()
        phone = (request.form.get('phone') or '').strip()
        if not customer_name or not phone:
            flash('Customer name and phone are required.', 'danger')
            return render_template('enquiries/form.html', form=form, title='Edit Enquiry')
        try:
            follow_up_raw = (request.form.get('follow_up_date') or '').strip()
            e.customer_name = customer_name
            e.company_name = (request.form.get('company_name') or '').strip()
            e.phone = phone
            e.alternate_number = (request.form.get('alternate_number') or '').strip()
            e.email = (request.form.get('email') or '').strip()
            e.address = (request.form.get('address') or '').strip()
            e.problem_description = (request.form.get('description') or '').strip()
            e.priority = (request.form.get('priority') or 'Medium').strip()
            e.follow_up_date = None
            if follow_up_raw:
                try:
                    e.follow_up_date = datetime.fromisoformat(follow_up_raw).date()
                except Exception:
                    e.follow_up_date = None
            e.status = (request.form.get('status') or 'New').strip()
            e.notes = (request.form.get('notes') or '').strip()
            db.session.commit()
            flash('Enquiry updated successfully.', 'success')
            return redirect(url_for('enquiries.list_enquiries'))
        except Exception as exc:
            current_app.logger.exception('Enquiry update failed: %s', exc)
            db.session.rollback()
            flash('Unable to update enquiry right now. Please try again once.', 'danger')
    return render_template('enquiries/form.html', form=form, title='Edit Enquiry')


@enquiries_bp.route('/export')
@login_required
def export_enquiries():
    enquiries = Enquiry.query.order_by(Enquiry.id.desc()).all()
    rows = [(e.enquiry_code, e.enquiry_date.strftime('%Y-%m-%d') if e.enquiry_date else '', e.customer_name, e.company_name or '', e.phone or '', e.email or '', e.problem_description or '', e.priority or '', e.status or '') for e in enquiries]
    return export_rows('enquiries.xlsx', 'Enquiries', ['Enquiry No','Date','Customer','Company','Phone','Email','Description','Priority','Status'], rows)
