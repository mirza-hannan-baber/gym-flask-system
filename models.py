from datetime import datetime, date
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db  # <-- Naye file se import karein
from sqlalchemy import JSON
from flask import url_for  # Add this import
from flask import current_app
import os

def get_pain_emoji(body_part):
    pain_emoji_map = {
        # English : Emoji (Updated to match <select> options)
        "head": "🤕",          # Head (Sir) - Migraine/Headache
        "neck": "👔",          # Neck (Gardaan) - Stiffness/Pain
        "upper_back": "🦴",    # Upper Back (Upar wali Kamar) - Strain
        "lower_back": "🦴",    # Lower Back (Niche wali Kamar) - Sciatica/Pain
        "shoulder": "💪",      # Shoulder (Kandha) - Rotator Cuff/Pain
        "elbow": "🦾",         # Elbow (Kohni) - Tennis Elbow
        "wrist": "🖐️",        # Wrist (Kalai) - Sprain/Pain
        "hip": "🍑",           # Hip (Koolha) - Joint Pain
        "knee": "🦵",          # Knee (Ghutna) - Ligament/Pain
        "ankle": "🦶",         # Ankle (Takhna) - Sprain/Swelling
        "foot": "🦶",          # Foot (Paon) - Heel Pain/Plantar
    }
    body_part_lower = body_part.lower()  # Case-insensitive matching
    return pain_emoji_map.get(body_part_lower, "🤷")  # Return emoji or default "🤷" if not found

def normalize_body_part(body_part):
    """Standardize body part naming for comparisons"""
    return body_part.lower().strip().replace(' ', '_')

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    profile_pic = db.Column(db.String(200), default='default.jpg')
    height = db.Column(db.Float)
    weight = db.Column(db.Float)
    goal = db.Column(db.String(20))
    injuries = db.Column(db.String(200))
    join_date = db.Column(db.DateTime, default=datetime.utcnow)
    is_admin = db.Column(db.Boolean, default=False)
    admin_since = db.Column(db.DateTime)
    
    # login_attempts = db.Column(db.Integer, default=0)
    # last_attempt = db.Column(db.DateTime)
    # Relationships
    workouts = db.relationship('Workout', backref='user', lazy=True)
    pains = db.relationship('PainReport', backref='user', lazy=True)
    progress = db.relationship('Progress', backref='user', lazy=True)
    diets = db.relationship('UserDiet', backref='user', lazy=True)
    # admin = db.relationship('Admin', backref='user', uselist=False)
    
    def get_profile_pic_url(self):
        if self.profile_pic and os.path.exists(os.path.join(current_app.config['UPLOAD_FOLDER'], self.profile_pic)):
            return url_for('static', filename=f'uploads/{self.profile_pic}')
        return url_for('static', filename='images/default_profile.jpg')
    # def get_profile_pic_url(self):
    #     if self.profile_pic and os.path.exists(os.path.join(current_app.config['UPLOAD_FOLDER'], self.profile_pic)):
    #         return url_for('static', filename=f'uploads/{self.profile_pic}')
    #     return url_for('static', filename='images/default_profile.jpg')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    def make_admin(self):
        self.is_admin = True
        self.admin_since = datetime.utcnow()
        db.session.commit()
    
    def remove_admin(self):
        self.is_admin = False
        self.admin_since = None
        db.session.commit()

class ActivityLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    action = db.Column(db.String(200))
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    user = db.relationship('User', backref='activities')
    @property
    def formatted_time(self):
        return self.timestamp.strftime('%Y-%m-%d %H:%M') if self.timestamp else ""


class Exercise(db.Model):
    __tablename__ = 'exercises'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    category = db.Column(db.String(20))
    difficulty = db.Column(db.String(20))
    calories = db.Column(db.Integer)
    safe_for = db.Column(db.String(200))
    body_part = db.Column(db.String(100), nullable=False)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))  # ✅ Ye line add karo
    
    def set_body_parts(self, body_parts):
        """Store body parts in standardized format"""
        parts = [normalize_body_part(bp) for bp in body_parts]
        self.body_part = ','.join(parts)
    
    def get_body_parts(self):
        """Retrieve body parts as set"""
        return {normalize_body_part(bp) for bp in self.body_part.split(',')}
    
# class WorkoutPlan(db.Model):
#     __tablename__ = 'workout_plans'
#     id = db.Column(db.Integer, primary_key=True)
#     user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
#     exercises = db.Column(JSON)
#     total_sets = db.Column(db.Integer)
#     date = db.Column(db.DateTime, default=datetime.utcnow)

# Association table for Workout and Exercise (many-to-many)
workout_exercise = db.Table(
    'workout_exercise',
    db.Column('workout_id', db.Integer, db.ForeignKey('workout_plans.id'), primary_key=True),
    db.Column('exercise_id', db.Integer, db.ForeignKey('exercises.id'), primary_key=True),
    db.Column('sets', db.Integer, default=3),  # Add sets and reps here if needed
    db.Column('reps', db.Integer, default=10)
)

class Workout(db.Model):
    __tablename__ = 'workout_plans'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    date = db.Column(db.Date, default=date.today, nullable=False)
    total_sets = db.Column(db.Integer)  # Optional, if you want to track this
    
    # Many-to-many relationship with Exercise
    exercises = db.relationship('Exercise', secondary=workout_exercise, backref='workouts')

class PainReport(db.Model):
    __tablename__ = 'pain_reports'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    body_part = db.Column(db.String(50), nullable=False)
    pain_level = db.Column(db.Integer, nullable=False)
    report_date = db.Column(db.DateTime, default=datetime.utcnow)
    def get_emoji(self):
        return get_pain_emoji(self.body_part)  # Upar wala function call karo


class Progress(db.Model):
    __tablename__ = 'progress'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    weight = db.Column(db.Float)
    body_fat = db.Column(db.Float)
    measurement_date = db.Column(db.DateTime, default=datetime.utcnow)

class DietPlan(db.Model):
    __tablename__ = 'diets'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    calories = db.Column(db.Integer)
    category = db.Column(db.String(20))
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    # admin_id = db.Column(db.Integer, db.ForeignKey('admins.id'))  # ✅ Ye line add karo

class UserDiet(db.Model):
    __tablename__ = 'user_diets'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    diet_id = db.Column(db.Integer, db.ForeignKey('diets.id'))
    assigned_date = db.Column(db.DateTime, default=datetime.utcnow)
    is_completed = db.Column(db.Boolean, default=False)
    
class WorkoutCompletion(db.Model):
    __tablename__ = 'workout_completions'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    workout_id = db.Column(db.Integer, db.ForeignKey('workout_plans.id'), nullable=False)
    completion_percentage = db.Column(db.Integer, nullable=False)  # Percentage (0-100)
    completion_date = db.Column(db.Date, nullable=False)  # Date of the workout being reported
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)  # When the user submitted the percentage

    user = db.relationship('User', backref='completions')
    workout = db.relationship('Workout', backref='completions')