import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Base Directory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Google API Configuration
# Support multiple keys for load balancing if needed
GOOGLE_API_KEYS = [
    os.getenv('GOOGLE_API_KEY'),
    os.getenv('GOOGLE_API_KEY_1'),
    os.getenv('GOOGLE_API_KEY_2')
]
GOOGLE_API_KEYS = [key for key in GOOGLE_API_KEYS if key]

if not GOOGLE_API_KEYS:
    # Fallback for development if .env is not set up yet
    # In production this should be handled strictly
    pass

# File Upload Configuration
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static/uploads')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'pdf'}

# Gemini Model Configuration
GEMINI_MODEL_NAME = "gemini-3-flash-preview" # Using a fast and capable model
GEMINI_TEMPERATURE = 0.01
GEMINI_MAX_TOKENS = 8192

# Secret Key for Flask Sessions
SECRET_KEY = os.getenv('SECRET_KEY', 'default_secret_key_for_dev')
