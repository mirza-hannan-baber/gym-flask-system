import os
from dotenv import load_dotenv
from datetime import datetime

# Load environment variables
load_dotenv()

class Config:
    # Core Config
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'super-secret-key'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///fitness.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # File Uploads Configuration
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
    MAX_CONTENT_LENGTH = 8 * 1024 * 1024  # 8MB max upload size
    DEFAULT_PROFILE_PIC = os.path.join('images', 'default_profile.jpg')
    
    # Ensure upload folder exists
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)

    # Login Manager
    LOGIN_DISABLED = False

    @staticmethod
    def init_app(app):
        """Initialize configuration with the app instance"""
        app.config.from_object(__class__)
        
        # Ensure upload folder exists (double check)
        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Instance variables (only if needed elsewhere)
UPLOAD_FOLDER = Config.UPLOAD_FOLDER
ALLOWED_EXTENSIONS = Config.ALLOWED_EXTENSIONS