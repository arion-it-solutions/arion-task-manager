from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, TextAreaField, SelectField, DateField, FloatField
from wtforms.validators import DataRequired, Length, Optional, EqualTo

ROLE_CHOICES = [('Admin','Admin'),('Manager','Manager'),('Team Lead','Team Lead'),('Staff','Staff')]
CUSTOMER_TYPES = [('Walk-in','Walk-in'),('Company','Company')]
PRIORITIES = [('Low','Low'),('Medium','Medium'),('High','High'),('Critical','Critical')]
ENQUIRY_STATUSES = [('New','New'),('Contacted','Contacted'),('Quotation Sent','Quotation Sent'),('Converted','Converted'),('Not Converted','Not Converted'),('Closed','Closed')]
TICKET_STATUSES = [('Open','Open'),('Assigned','Assigned'),('In Progress','In Progress'),('Waiting for Spare','Waiting for Spare'),('Waiting for Customer Approval','Waiting for Customer Approval'),('Resolved','Resolved'),('Closed','Closed'),('Reopened','Reopened'),('Cancelled','Cancelled')]
JOB_STATUSES = [('Pending','Pending'),('Progress','Progress'),('Waiting Cus Confi','Waiting Cus Confi'),('Hold to HO','Hold to HO'),('Hold in HO','Hold in HO'),('Waiting for Rm','Waiting for Rm'),('Ready','Ready'),('Ready Return','Ready Return'),('Delivered','Delivered')]

class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Length(max=120)])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Login')


class SetupAdminForm(FlaskForm):
    name = StringField('Admin Name', validators=[DataRequired()])
    email = StringField('Admin Email', validators=[DataRequired(), Length(max=120)])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6, max=128)])
    confirm_password = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('password', message='Passwords must match')])
    submit = SubmitField('Create Admin')

class UserForm(FlaskForm):
    name = StringField('Name', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), Length(max=120)])
    phone = StringField('Phone', validators=[Optional(), Length(max=20)])
    role = SelectField('Role', choices=ROLE_CHOICES)
    skills = TextAreaField('Skills', validators=[Optional()])
    password = PasswordField('Password', validators=[Optional(), Length(min=6, max=128)])
    confirm_password = PasswordField('Confirm Password', validators=[Optional(), EqualTo('password', message='Passwords must match')])
    submit = SubmitField('Save User')

class CustomerForm(FlaskForm):
    customer_type = SelectField('Customer Type', choices=CUSTOMER_TYPES)
    name = StringField('Customer Name', validators=[DataRequired()])
    company_name = StringField('Company Name', validators=[Optional()])
    phone = StringField('Phone', validators=[DataRequired()])
    email = StringField('Email', validators=[Optional()])
    address = TextAreaField('Address', validators=[Optional()])
    gst = StringField('GST', validators=[Optional()])
    notes = TextAreaField('Notes', validators=[Optional()])
    submit = SubmitField('Save Customer')

class EnquiryForm(FlaskForm):
    customer_name = StringField('Customer Name', validators=[DataRequired()])
    company_name = StringField('Company Name', validators=[Optional()])
    phone = StringField('Phone', validators=[DataRequired()])
    alternate_number = StringField('Alternate Number', validators=[Optional()])
    email = StringField('Email', validators=[Optional()])
    address = TextAreaField('Address', validators=[Optional()])
    description = TextAreaField('Description', validators=[Optional()])
    priority = SelectField('Priority', choices=PRIORITIES)
    follow_up_date = DateField('Follow-up Date', validators=[Optional()])
    status = SelectField('Status', choices=ENQUIRY_STATUSES)
    notes = TextAreaField('Notes', validators=[Optional()])
    submit = SubmitField('Save Enquiry')

class JobForm(FlaskForm):
    customer_type = SelectField('Customer Type', choices=CUSTOMER_TYPES)
    customer_lookup = StringField('Customer Name', validators=[DataRequired()])
    company_name = StringField('Company Name', validators=[Optional()])
    phone = StringField('Phone', validators=[Optional()])
    email = StringField('Email', validators=[Optional()])
    address = TextAreaField('Address', validators=[Optional()])
    device_type = StringField('Device', validators=[Optional()])
    brand = StringField('Brand', validators=[Optional()])
    model = StringField('Model', validators=[Optional()])
    serial_number = StringField('Serial Number', validators=[Optional()])
    accessories_received = TextAreaField('Accessories Received', validators=[Optional()])
    physical_condition = TextAreaField('Physical Condition', validators=[Optional()])
    problem_reported = TextAreaField('Problem Reported', validators=[DataRequired()])
    priority = SelectField('Priority', choices=PRIORITIES)
    estimated_cost = FloatField('Estimated Cost', validators=[Optional()])
    spare_parts_used = TextAreaField('Spare Parts Used', validators=[Optional()])
    assigned_user_id = SelectField('Assigned User', coerce=int, validators=[Optional()])
    service_status = SelectField('Service Status', choices=JOB_STATUSES)
    antivirus_required = SelectField('Antivirus Required?', choices=[('No','No'),('Yes','Yes')])
    device_password = StringField('Password', validators=[Optional(), Length(max=120)])
    delivered_date = DateField('Delivered Date', validators=[Optional()])
    submit = SubmitField('Save Job Card')

class ComplaintForm(FlaskForm):
    customer_name = StringField('User Name', validators=[DataRequired()])
    company_name = StringField('Company Name', validators=[Optional()])
    phone = StringField('Phone', validators=[DataRequired()])
    email = StringField('Email', validators=[Optional()])
    priority = SelectField('Priority', choices=PRIORITIES)
    issue_started = DateField('Issue Started', validators=[Optional()])
    description = TextAreaField('Description', validators=[DataRequired()])
    submit = SubmitField('Raise Complaint')
