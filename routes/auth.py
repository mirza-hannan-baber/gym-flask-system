# from flask import Blueprint, render_template

# auth_bp = Blueprint('auth', __name__)

# @auth_bp.route('/login')
# def login():
#     return render_template('auth/login.html')

# @auth_bp.route('/signup')
# def signup():
#     return render_template('auth/signup.html')



from flask import Blueprint, render_template, request, redirect, url_for, flash
from models import User
from extensions import db
from werkzeug.security import generate_password_hash
from flask_login import login_user, logout_user

auth_bp = Blueprint('auth', __name__)

# ✅ Login Route (Fixed)
@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        # Check user in database (dummy example)
        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            login_user(user)  # Login success
            if user.is_admin:
                return redirect(url_for('admin.dashboard'))
            return redirect(url_for('user.dashboard'))
        
        else:
            flash('Invalid email/password!', 'error')
    
    return render_template('auth/login.html')

# @auth_bp.route('/login', methods=['GET', 'POST'])
# def login():
#     if request.method == 'POST':
#         username = request.form.get('username').strip()
#         password = request.form.get('password')
        
#         user = User.query.filter_by(username=username).first()
        
#         # Rate limiting check
#         if user and user.login_attempts >= 3:
#             last_attempt = user.last_attempt or datetime.min
#             if (datetime.utcnow() - last_attempt).seconds < 300:
#                 flash('Too many attempts. Try again in 5 minutes.', 'error')
#                 return redirect(url_for('auth.login'))
        
#         # Credential validation
#         if user and user.check_password(password):
#             user.login_attempts = 0
#             db.session.commit()
#             login_user(user)
            
#             next_page = request.args.get('next')
#             if next_page:
#                 return redirect(next_page)
#             elif user.is_admin:
#                 return redirect(url_for('admin.dashboard'))
#             return redirect(url_for('user.dashboard'))
#         else:
#             if user:
#                 user.login_attempts += 1
#                 user.last_attempt = datetime.utcnow()
#                 db.session.commit()
#             flash('Invalid username or password', 'error')
    
#     return render_template('auth/login.html')

# ✅ Signup Route (Fixed)
@auth_bp.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        
        # Create new user
        new_user = User(
            username=username,
            email=email,
            password_hash=generate_password_hash(password),
            height=request.form.get('height'),
            weight=request.form.get('weight'),
            goal=request.form.get('goal')
        )
        db.session.add(new_user)
        db.session.commit()
        
        return redirect(url_for('auth.login'))
    
    return render_template('auth/signup.html')

@auth_bp.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('auth.login'))