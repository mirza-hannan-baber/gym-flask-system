from flask import Flask, redirect, url_for
from extensions import db, login_manager, migrate  # <-- Naye file se import karein
from config import Config
# from flask_wtf.csrf import CSRFProtect

def format_datetime(value, format='%Y-%m-%d %H:%M'):
    """Custom datetime formatter"""
    if value is None:
        return ""
    return value.strftime(format)


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    Config.init_app(app)  # Explicitly initialize config
    # csrf = CSRFProtect(app)
    
    # Extensions initialize karein
    db.init_app(app)
    migrate.init_app(app, db)
    
    login_manager.init_app(app)
    # csrf = CSRFProtect(app)
    from models import User, Exercise, Workout, WorkoutCompletion, PainReport, Progress, DietPlan, UserDiet, ActivityLog
    login_manager.login_view = 'auth.login'
    
    @login_manager.user_loader
    def load_user(user_id):
        
        return User.query.get(int(user_id))
    
    # Models ko baad mein import karein
   
    # from models import *
    # Blueprints register karein
    from routes.auth import auth_bp
    from routes.user import user_bp
    from routes.admin import admin_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(user_bp, url_prefix='/user')
    app.register_blueprint(admin_bp, url_prefix='/admin')

    # Root route
    @app.route('/')
    def home():
        return redirect(url_for('auth.login'))

    # Database tables create karein
    with app.app_context():
        db.create_all()

    return app

if __name__ == '__main__':
    app = create_app()
    app.run(host='0.0.0.0', port=5000, debug=True)