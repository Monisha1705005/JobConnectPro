# models.py
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

db = SQLAlchemy()

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    email = db.Column(db.String(100), unique=True, nullable=False)
    password_hash= db.Column(db.String(200))
    role = db.Column(db.String(10), default="user")  # 'admin' or 'user'
    skills =db.Column(db.String(200))
    bio = db.Column(db.Text)
    phone = db.Column(db.String(20))
    profile_pic = db.Column(db.String(200))
    # set password
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    # check password
    def check_password(self, password):
        if not self.password_hash:
            return False
        return check_password_hash(self.password_hash, password)


class Stats(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    active_jobs = db.Column(db.Integer, default=0)
    companies = db.Column(db.Integer, default=0)
    job_seekers = db.Column(db.Integer, default=0)
    successful_hires = db.Column(db.Integer, default=0)


class Job(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    company = db.Column(db.String(200), nullable=True)
    location = db.Column(db.String(200), nullable=True)
    job_type = db.Column(db.String(100), nullable=True)
    salary = db.Column(db.String(100), nullable=True)
    skills = db.Column(db.String(300), nullable=True)     # comma-separated
    description = db.Column(db.Text, nullable=True)
    logo_filename = db.Column(db.String(200), nullable=True)
    tags = db.Column(db.String(300), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    company_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    applied_on=db.Column(db.DateTime, default=datetime.utcnow)

    
# ...existing code.
class Application(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    job_id = db.Column(db.Integer, db.ForeignKey('job.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    name = db.Column(db.String(200), nullable=False)
    email = db.Column(db.String(200), nullable=False)
    resume_filename = db.Column(db.String(200), nullable=True)
    status = db.Column(db.String(50), default='Applied')
    applied_on=db.Column(db.DateTime, default=datetime.utcnow)
    user = db.relationship("User", backref="applications")
    job = db.relationship("Job", backref="applications")

class Employee(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(150), nullable=False, unique=True)
    phone = db.Column(db.String(20))
    position = db.Column(db.String(100))
    experience = db.Column(db.String(200))
    skills = db.Column(db.String(300))
    role = db.Column(db.String(10), default="employee")
    profile_pic = db.Column(db.String(200))
    resume_filename = db.Column(db.String(200))
    def __repr__(self):
        return f'<Employee {self.name}>'
    
\

class SkillAssessment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    score = db.Column(db.Integer)
    passed = db.Column(db.Boolean, default=False)
    date = db.Column(db.DateTime, default=datetime.utcnow)



