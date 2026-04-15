from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for, current_app
from flask_login import login_required
from .. import db
from ..forms import CustomerForm
from ..models import Customer
from ..export_utils import export_rows
from ..utils import next_code, role_required

customers_bp = Blueprint('customers', __name__, url_prefix='/customers')


def next_customer_code():
    return next_code('CUS', [c[0] for c in db.session.query(Customer.customer_code).all()], year='')


@customers_bp.route('/')
@login_required
@role_required('Admin','Manager','Team Lead','Staff')
def list_customers():
    q = Customer.query
    search = request.args.get('search', '').strip()
    ctype = request.args.get('customer_type', '')
    if search:
        q = q.filter((Customer.name.ilike(f'%{search}%')) | (Customer.company_name.ilike(f'%{search}%')) | (Customer.phone.ilike(f'%{search}%')))
    if ctype:
        q = q.filter(Customer.customer_type == ctype)
    return render_template('customers/list.html', customers=q.order_by(Customer.id.desc()).all())


@customers_bp.route('/lookup')
@login_required
def customer_lookup():
    term = request.args.get('q', '').strip().lower()
    ctype = request.args.get('customer_type', '').strip()
    q = Customer.query
    if ctype:
        q = q.filter(Customer.customer_type == ctype)
    if term:
        q = q.filter((Customer.name.ilike(f'%{term}%')) | (Customer.company_name.ilike(f'%{term}%')))
    items = []
    for c in q.order_by(Customer.name).limit(12).all():
        label = f"{c.name} - {c.company_name}" if c.company_name else c.name
        items.append({'id': c.id, 'label': label, 'name': c.name, 'company_name': c.company_name or '', 'phone': c.phone or '', 'email': c.email or '', 'address': c.address or '', 'customer_type': c.customer_type})
    return jsonify(items)


@customers_bp.route('/new', methods=['GET','POST'])
@login_required
@role_required('Admin')
def create_customer():
    form = CustomerForm(meta={'csrf': False})
    if request.method == 'POST':
        name = (request.form.get('name') or '').strip()
        phone = (request.form.get('phone') or '').strip()
        if not name or not phone:
            flash('Name and phone are required.', 'danger')
            return render_template('customers/form.html', form=form, title='Add Customer')
        try:
            company_name = (request.form.get('company_name') or '').strip()
            email = (request.form.get('email') or '').strip()
            customer = Customer.query.filter_by(phone=phone).first()
            if not customer and email:
                customer = Customer.query.filter_by(email=email).first()
            if customer:
                customer.name = name
                customer.company_name = company_name
                customer.phone = phone
                customer.email = email
                customer.address = (request.form.get('address') or '').strip()
                customer.gst = (request.form.get('gst') or '').strip()
                customer.customer_type = (request.form.get('customer_type') or 'Walk-in').strip() or 'Walk-in'
                customer.notes = (request.form.get('notes') or '').strip()
            else:
                customer = Customer(
                    customer_code=next_customer_code(),
                    name=name,
                    company_name=company_name,
                    phone=phone,
                    email=email,
                    address=(request.form.get('address') or '').strip(),
                    gst=(request.form.get('gst') or '').strip(),
                    customer_type=(request.form.get('customer_type') or 'Walk-in').strip() or 'Walk-in',
                    notes=(request.form.get('notes') or '').strip(),
                )
                db.session.add(customer)
            db.session.commit()
            flash('Customer saved successfully.', 'success')
            return redirect(url_for('customers.list_customers'))
        except Exception as exc:
            current_app.logger.exception('Customer save failed: %s', exc)
            db.session.rollback()
            flash('Unable to save customer right now. Please try again once.', 'danger')
    return render_template('customers/form.html', form=form, title='Add Customer')


@customers_bp.route('/<int:customer_id>/edit', methods=['GET','POST'])
@login_required
@role_required('Admin')
def edit_customer(customer_id):
    customer = db.session.get(Customer, customer_id)
    form = CustomerForm(obj=customer, meta={'csrf': False})
    if request.method == 'POST':
        name = (request.form.get('name') or '').strip()
        phone = (request.form.get('phone') or '').strip()
        if not name or not phone:
            flash('Name and phone are required.', 'danger')
            return render_template('customers/form.html', form=form, title='Edit Customer')
        try:
            customer.name = name
            customer.company_name = (request.form.get('company_name') or '').strip()
            customer.phone = phone
            customer.email = email
            customer.address = (request.form.get('address') or '').strip()
            customer.gst = (request.form.get('gst') or '').strip()
            customer.customer_type = (request.form.get('customer_type') or 'Walk-in').strip() or 'Walk-in'
            customer.notes = (request.form.get('notes') or '').strip()
            db.session.commit()
            flash('Customer updated successfully.', 'success')
            return redirect(url_for('customers.list_customers'))
        except Exception as exc:
            current_app.logger.exception('Customer update failed: %s', exc)
            db.session.rollback()
            flash('Unable to update customer right now. Please try again once.', 'danger')
    return render_template('customers/form.html', form=form, title='Edit Customer')


@customers_bp.route('/export')
@login_required
@role_required('Admin','Manager','Team Lead','Staff')
def export_customers():
    customers = Customer.query.order_by(Customer.id.desc()).all()
    rows = [(c.customer_code, c.name, c.company_name or '', c.phone or '', c.email or '', c.address or '', c.customer_type or '') for c in customers]
    return export_rows('customers.xlsx', 'Customers', ['Customer No','Name','Company','Phone','Email','Address','Type'], rows)
