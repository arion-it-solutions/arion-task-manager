from datetime import date, datetime
from flask import Blueprint, redirect, render_template, request, url_for, flash, current_app
from flask_login import current_user, login_required
from .. import db
from ..forms import ComplaintForm
from ..models import Customer, History, Ticket, User
from ..export_utils import export_rows
from ..utils import add_history, next_code

tickets_bp = Blueprint('tickets', __name__, url_prefix='/tickets')
STATUSES = ['Open','Assigned','In Progress','Waiting for Spare','Waiting for Customer Approval','Resolved','Closed','Reopened','Cancelled']

def safe_customer_code():
    existing = [c[0] for c in db.session.query(Customer.customer_code).all()]
    return next_code('CUS', existing, year='')

def next_ticket_code():
    return next_code('TKT', [t[0] for t in db.session.query(Ticket.ticket_number).all()])

def get_or_create_customer(name, company_name, phone, email):
    name=(name or '').strip(); company_name=(company_name or '').strip(); phone=(phone or '').strip(); email=(email or '').strip(); customer=None
    if company_name:
        customer = Customer.query.filter(Customer.company_name.ilike(company_name)).first()
    if not customer and name and phone:
        customer = Customer.query.filter(Customer.name.ilike(name), Customer.phone == phone).first()
    if not customer and name:
        customer = Customer.query.filter(Customer.name.ilike(name)).first()
    if customer:
        if phone: customer.phone = phone
        if email: customer.email = email
        if company_name: customer.company_name = company_name
        return customer
    c = Customer(customer_code=safe_customer_code(), name=name or company_name or 'Customer', company_name=company_name, phone=phone or '-', email=email, customer_type='Company' if company_name else 'Walk-in')
    db.session.add(c)
    db.session.flush()
    return c

@tickets_bp.route('/')
@login_required
def list_tickets():
    q = Ticket.query.filter(Ticket.status != 'Closed')
    status = request.args.get('status','')
    if status:
        q = q.filter(Ticket.status == status)
    start = request.args.get('start_date','').strip()
    end = request.args.get('end_date','').strip()
    if start:
        q = q.filter(Ticket.complaint_date >= datetime.fromisoformat(start + 'T00:00:00'))
    if end:
        q = q.filter(Ticket.complaint_date <= datetime.fromisoformat(end + 'T23:59:59'))
    users = User.query.filter_by(is_active_user=True).order_by(User.name).all()
    return render_template('tickets/list.html', tickets=q.order_by(Ticket.id.desc()).all(), users=users, status_options=STATUSES)

@tickets_bp.route('/database')
@login_required
def ticket_database():
    tickets = Ticket.query.filter_by(status='Closed').order_by(Ticket.id.desc()).all()
    return render_template('tickets/archive.html', tickets=tickets, users=User.query.filter_by(is_active_user=True).order_by(User.name).all(), status_options=STATUSES)


@tickets_bp.route('/complaints', methods=['GET','POST'])
def raise_complaint():
    form = ComplaintForm(meta={'csrf': False})
    success = request.args.get('success') == '1'
    error_message = None
    if request.method == 'POST':
        customer_name = (request.form.get('customer_name') or '').strip()
        company_name = (request.form.get('company_name') or '').strip()
        phone = (request.form.get('phone') or '').strip()
        email = (request.form.get('email') or '').strip()
        priority = (request.form.get('priority') or 'Medium').strip()
        description = (request.form.get('description') or '').strip()
        issue_started_raw = (request.form.get('issue_started') or '').strip()

        if not customer_name or not phone or not description:
            error_message = 'Please fill the required fields correctly.'
        else:
            try:
                issue_started = None
                if issue_started_raw:
                    try:
                        issue_started = datetime.fromisoformat(issue_started_raw).date()
                    except Exception:
                        issue_started = None

                customer = get_or_create_customer(customer_name, company_name, phone, email)
                db.session.flush()

                ticket = Ticket(
                    ticket_number=next_ticket_code(),
                    customer_id=customer.id if customer else None,
                    phone=phone,
                    issue_started=issue_started,
                    complaint_type='Customer Complaint',
                    complaint_description=description,
                    service_category='Complaint',
                    priority=priority if priority in ['Low','Medium','High','Critical'] else 'Medium',
                    assigned_user_id=None,
                    status='Open',
                    customer_remarks=''
                )
                db.session.add(ticket)
                db.session.commit()

                try:
                    add_history(db, History, 'ticket', ticket.id, ticket.status, 'Complaint raised by customer', None)
                    if phone:
                        greeting = f"Hello {customer.name}," if (customer and customer.name) else 'Hello Customer,'
                        message = (
                            f"{greeting}\n\n"
                            'Your service request has been received by ARION IT SOLUTIONS.\n\n'
                            'Our support team will contact you shortly regarding the next steps.\n\n'
                            'Thank you for Choosing us.\n'
                            '– *ARION IT SOLUTIONS*'
                        )
                        add_history(db, History, 'ticket', ticket.id, ticket.status, f'WhatsApp template prepared\n{message}', None)
                    db.session.commit()
                except Exception:
                    db.session.rollback()

                return redirect(url_for('tickets.raise_complaint', success='1'))
            except Exception as exc:
                current_app.logger.exception('Complaint submission failed: %s', exc)
                db.session.rollback()
                error_message = 'Unable to submit complaint right now. Please try again once.'
    return render_template('tickets/public_raise.html', form=form, success=success, error_message=error_message)

@tickets_bp.route('/<int:ticket_id>/quick-update', methods=['POST'])

@login_required
def quick_update(ticket_id):
    ticket = db.session.get(Ticket, ticket_id)
    new_status = request.form.get('status', '').strip(); resolution_summary = (request.form.get('resolution_summary', '') or '').strip(); assigned_user_id = (request.form.get('assigned_user_id') or '').strip()
    old_status = ticket.status
    if new_status in STATUSES:
        ticket.status = new_status
        if new_status == 'Closed': ticket.closed_date = date.today()
    if 'resolution_summary' in request.form:
        ticket.resolution_summary = resolution_summary
    if assigned_user_id != '':
        ticket.assigned_user_id = int(assigned_user_id) if assigned_user_id else None
    note = 'Quick update'
    if old_status != ticket.status: note = f'Status changed from {old_status} to {ticket.status}'
    if 'resolution_summary' in request.form: note = (note + ' | Resolution note updated').strip()
    if assigned_user_id != '': note = (note + ' | Assignment updated').strip()
    add_history(db, History, 'ticket', ticket.id, ticket.status, note, current_user.id)
    db.session.commit()
    destination = 'tickets.ticket_database' if request.args.get('archive') == '1' else 'tickets.list_tickets'
    return redirect(url_for(destination, status=request.args.get('status',''), start_date=request.args.get('start_date',''), end_date=request.args.get('end_date','')))

@tickets_bp.route('/<int:ticket_id>')
@login_required
def view_ticket(ticket_id):
    ticket = db.session.get(Ticket, ticket_id); history = History.query.filter_by(entity_type='ticket', entity_id=ticket.id).order_by(History.id.desc()).all(); return render_template('tickets/detail.html', ticket=ticket, history=history)


@tickets_bp.route('/export')
@login_required
def export_tickets():
    tickets = Ticket.query.order_by(Ticket.id.desc()).all()
    rows = [(t.ticket_number, t.customer.name if t.customer else '', t.customer.company_name if t.customer and t.customer.company_name else '', t.phone or '', t.customer.email if t.customer and t.customer.email else '', t.issue_started.strftime('%Y-%m-%d') if t.issue_started else '', t.complaint_description or '', t.priority or '', t.status or '', t.assigned_user.name if t.assigned_user else '', t.resolution_summary or '') for t in tickets]
    return export_rows('tickets.xlsx', 'Tickets', ['Ticket No','Customer','Company','Phone','Email','Issue Started','Description','Priority','Status','Assigned To','Note'], rows)
