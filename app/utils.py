from functools import wraps
from datetime import datetime, timedelta, timezone
import socket
from flask import flash, redirect, request, url_for
from flask_login import current_user

IST = timezone(timedelta(hours=5, minutes=30))
UTC = timezone.utc


def role_required(*roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for('auth.login'))
            if current_user.role not in roles:
                flash('You do not have permission to access this page.', 'danger')
                return redirect(url_for('dashboard.home'))
            return fn(*args, **kwargs)
        return wrapper
    return decorator


def status_color(status):
    mapping = {
        'Pending': 'warning', 'Progress': 'primary', 'Process': 'primary', 'Waiting Cus Confi': 'warning', 'Hold to HO': 'secondary',
        'Hold in HO': 'secondary', 'Waiting for Rm': 'info', 'Ready': 'success', 'Ready Return': 'success',
        'Delivered': 'dark', 'New': 'primary', 'Contacted': 'info', 'Quotation Sent': 'warning', 'Converted': 'success',
        'Not Converted': 'secondary', 'Closed': 'dark', 'Open': 'danger', 'Assigned': 'primary', 'In Progress': 'warning',
        'Waiting for Spare': 'secondary', 'Waiting for Customer Approval': 'info', 'Resolved': 'success', 'Reopened': 'danger',
        'Cancelled': 'dark', 'High': 'danger', 'Medium': 'warning', 'Low': 'secondary', 'Critical': 'danger'
    }
    return mapping.get(status, 'secondary')


def next_code(prefix, existing_codes, year=None):
    if year is None:
        year = datetime.now(IST).strftime('%y')
    use_dash = year != ''
    prefix_text = f'{prefix}{year}-' if use_dash else f'{prefix}'
    used = set()
    for code in existing_codes or []:
        code = str(code or '').strip()
        if not code.startswith(prefix_text):
            continue
        if use_dash:
            tail = code.split('-')[-1]
        else:
            tail = code[len(prefix_text):]
        if tail.isdigit():
            value = int(tail)
            if 1 <= value <= 9999:
                used.add(value)
    for value in range(1, 10000):
        if value not in used:
            return f'{prefix_text}{value:04d}'
    raise ValueError(f'No free {prefix_text} codes available between 0001 and 9999.')


def next_emp_id(existing_codes):
    used = set()
    for code in existing_codes or []:
        digits = ''.join(ch for ch in str(code) if ch.isdigit())
        if digits:
            used.add(int(digits))
    for value in range(1, 10000):
        if value not in used:
            return f'EMP{value:04d}'
    raise ValueError('No free employee IDs available between 0001 and 9999.')


def apply_datetime_range(query, model, field='created_at'):
    col = getattr(model, field)
    start = request.args.get('start_date', '').strip()
    end = request.args.get('end_date', '').strip()
    if start:
        query = query.filter(col >= start)
    if end:
        if field.endswith('date'):
            query = query.filter(col <= end)
        else:
            query = query.filter(col <= datetime.fromisoformat(end + 'T23:59:59'))
    return query


def add_history(db, History, entity_type, entity_id, status, note, updated_by):
    db.session.add(History(entity_type=entity_type, entity_id=entity_id, status=status, note=note, updated_by=updated_by))


def to_ist(value):
    if not value:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(IST)


def format_dt_date(value):
    local_dt = to_ist(value)
    return local_dt.strftime('%d %b, %y') if local_dt else '-'


def format_dt_time(value):
    local_dt = to_ist(value)
    return local_dt.strftime('%I.%M %p').lstrip('0').lower() if local_dt else '-'


def get_lan_access_url(port=5000):
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(('8.8.8.8', 80))
        ip = s.getsockname()[0]
        s.close()
    except Exception:
        ip = '127.0.0.1'
    return f'http://{ip}:{port}'
