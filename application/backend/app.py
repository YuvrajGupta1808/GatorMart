import os
from flask import Flask
from flask_login import LoginManager
from dotenv import load_dotenv
from routes.auth import auth_bp, User
from routes.items import items_bp
from routes.pages import pages_bp
from routes.utility import init_pool, close_db, get_db

# Load environment variables from .env file
load_dotenv()

app = Flask(__name__, static_folder="../frontend/static", template_folder="../frontend/templates")
app.secret_key = 'ABC123' 

# Initialize Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'auth.login'

@login_manager.user_loader
def load_user(user_id):
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM users WHERE id = %s", (user_id,))
    user_data = cursor.fetchone()
    cursor.close()
    conn.close()
    
    if user_data:
        return User(user_data['id'], user_data['email'], user_data['password'])
    return None

# Database configuration from environment variables
app.config['DATABASE_HOST'] = os.getenv('DATABASE_HOST')
app.config['DATABASE_USER'] = os.getenv('DATABASE_USER')
app.config['DATABASE_PASSWORD'] = os.getenv('DATABASE_PASSWORD')
app.config['DATABASE_DB'] = os.getenv('DATABASE_DB')
app.config['DATABASE_PORT'] = os.getenv('DATABASE_PORT')

# Initialize connection pool within app context
with app.app_context():
    init_pool()

# Register blueprints
app.register_blueprint(auth_bp)
app.register_blueprint(items_bp)
app.register_blueprint(pages_bp)

# Register database close function
app.teardown_appcontext(close_db)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=True)
