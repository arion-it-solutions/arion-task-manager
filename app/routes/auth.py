from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import current_user, login_required, login_user, logout_user
from .. import db
from ..forms import LoginForm, UserForm, SetupAdminForm
from ..models import User
from ..utils import role_required, next_emp_id

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/setup-admin', methods=['GET', 'POST'])
def setup_admin():
    if User.query.count() > 0:
        return redirect(url_for('auth.login'))
    form = SetupAdminForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        admin = User(emp_id=next_emp_id([u[0] for u in db.session.query(User.emp_id).all()]), name=form.name.data.strip(), email=email, role='Admin', phone='', skills='')
        admin.set_password(form.password.data)
        db.session.add(admin)
        db.session.commit()
        flash('Admin account created. Please log in.', 'success')
        return redirect(url_for('auth.login'))
    return render_template('auth/setup_admin.html', form=form, title='Create Admin')

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if User.query.count() == 0:
        return redirect(url_for('auth.setup_admin'))
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.home'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.strip().lower()).first()
        if user and user.check_password(form.password.data) and user.is_active_user:
            login_user(user)
            return redirect(url_for('dashboard.home'))
        flash('Invalid email or password.', 'danger')
    return render_template('auth/login.html', form=form)

@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('auth.login'))

@auth_bp.route('/users/new', methods=['GET', 'POST'])
@login_required
@role_required('Admin')
def create_user():
    form = UserForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        if User.query.filter_by(email=email).first():
            flash('A user with this email already exists.', 'warning')
        else:
            user = User(emp_id=next_emp_id([u[0] for u in db.session.query(User.emp_id).all()]), name=form.name.data.strip(), email=email, phone=(form.phone.data or '').strip(), role=form.role.data, skills=(form.skills.data or '').strip(), is_active_user=True)
            user.set_password(form.password.data or 'password123')
            db.session.add(user)
            db.session.commit()
            flash('User created successfully.', 'success')
            return redirect(url_for('staff.list_users'))
    return render_template('auth/create_user.html', form=form, title='Create User')

@auth_bp.route('/users/<int:user_id>/edit', methods=['GET', 'POST'])
@login_required
@role_required('Admin')
def edit_user(user_id):
    user = db.session.get(User, user_id)
    form = UserForm(obj=user)
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        existing = User.query.filter(User.email == email, User.id != user.id).first()
        if existing:
            flash('Another user already uses this email.', 'warning')
        else:
            user.name = form.name.data.strip()
            user.email = email
            user.phone = (form.phone.data or '').strip()
            user.role = form.role.data
            user.skills = (form.skills.data or '').strip()
            if form.password.data:
                user.set_password(form.password.data)
            db.session.commit()
            flash('User updated successfully.', 'success')
            return redirect(url_for('staff.list_users'))
    elif not form.is_submitted():
        form.name.data = user.name
        form.email.data = user.email
        form.phone.data = user.phone
        form.role.data = user.role
        form.skills.data = user.skills
    return render_template('auth/create_user.html', form=form, title='Edit User')
