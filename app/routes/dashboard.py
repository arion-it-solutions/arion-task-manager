from flask import Blueprint, render_template, request
from flask_login import login_required
from ..models import ServiceJob, Ticket
from ..utils import apply_datetime_range, get_lan_access_url

dashboard_bp = Blueprint('dashboard', __name__)
JOB_STATUSES = ['Pending','Progress','Waiting Cus Confi','Hold to HO','Hold in HO','Waiting for Rm','Ready','Ready Return','Delivered']

@dashboard_bp.route('/')
@login_required
def home():
    status = request.args.get('status', '').strip()
    search = request.args.get('search', '').strip().lower()
    q = ServiceJob.query.filter(ServiceJob.service_status != 'Delivered')
    if status:
        q = q.filter(ServiceJob.service_status == status)
    q = apply_datetime_range(q, ServiceJob, 'created_at')
    jobs = q.order_by(ServiceJob.id.desc()).limit(100).all()
    if search:
        jobs = [j for j in jobs if search in (j.job_card_number or '').lower() or search in (j.phone or '').lower() or search in ((j.customer.name if j.customer else '') or '').lower() or search in ((j.customer.company_name if j.customer else '') or '').lower()]
    total_tickets = Ticket.query.filter(Ticket.status != 'Closed').count()
    total_jc = ServiceJob.query.filter(ServiceJob.service_status != 'Delivered').count()
    pending_jc = ServiceJob.query.filter(ServiceJob.service_status.in_(['Pending','Progress','Waiting Cus Confi','Hold to HO','Hold in HO','Waiting for Rm'])).count()
    completed_jc = ServiceJob.query.filter(ServiceJob.service_status.in_(['Ready','Ready Return'])).count()
    return render_template('dashboard/index.html', data={'total_tickets': total_tickets, 'total_jc': total_jc, 'pending_jc': pending_jc, 'completed_jc': completed_jc}, jobs=jobs[:25], total_jobs=total_jc, status_options=JOB_STATUSES, lan_url=get_lan_access_url())
