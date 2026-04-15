from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import login_required
from .. import db
from ..models import ServiceJob, Ticket, User
from ..utils import role_required

staff_bp = Blueprint('staff', __name__, url_prefix='/users')


@staff_bp.route('/')
@login_required
@role_required('Admin')
def list_users():
    users = User.query.order_by(User.name).all()
    workloads = {u.id: {'jobs': ServiceJob.query.filter_by(assigned_user_id=u.id).filter(ServiceJob.service_status != 'Delivered').count(), 'tickets': Ticket.query.filter_by(assigned_user_id=u.id).filter(Ticket.status.notin_(['Resolved','Closed','Cancelled'])).count()} for u in users}
    return render_template('staff/list.html', staff_members=users, workloads=workloads)


@staff_bp.route('/<int:user_id>/toggle', methods=['POST'])
@login_required
@role_required('Admin')
def toggle_user(user_id):
    user = db.session.get(User, user_id)
    active_admins = User.query.filter_by(role='Admin', is_active_user=True).count()
    if user.role == 'Admin' and user.is_active_user and active_admins <= 1:
        flash('At least one active admin is required.', 'warning')
    else:
        user.is_active_user = not user.is_active_user
        db.session.commit()
        flash('User status updated.', 'success')
    return redirect(url_for('staff.list_users'))


@staff_bp.route('/<int:user_id>/delete', methods=['POST'])
@login_required
@role_required('Admin')
def delete_user(user_id):
    user = db.session.get(User, user_id)
    admin_count = User.query.filter_by(role='Admin').count()
    if user.role == 'Admin' and admin_count <= 1:
        flash('At least one admin must remain.', 'warning')
    else:
        db.session.delete(user)
        db.session.commit()
        flash('User deleted.', 'success')
    return redirect(url_for('staff.list_users'))
