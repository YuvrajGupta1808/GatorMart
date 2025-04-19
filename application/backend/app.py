import os
from flask import Flask
from dotenv import load_dotenv
from routes.auth import auth_bp
from routes.items import items_bp
from routes.pages import pages_bp
from routes.utility import close_db

# Load environment variables from .env file
load_dotenv()

app = Flask(__name__, static_folder="../frontend/static", template_folder="../frontend/templates")
app.secret_key = 'ABC123' 

# Register blueprints
app.register_blueprint(auth_bp)
app.register_blueprint(items_bp)
app.register_blueprint(pages_bp)

# Database configuration from environment variables
app.config['DATABASE_HOST'] = os.getenv('DATABASE_HOST')
app.config['DATABASE_USER'] = os.getenv('DATABASE_USER')
app.config['DATABASE_PASSWORD'] = os.getenv('DATABASE_PASSWORD')
app.config['DATABASE_DB'] = os.getenv('DATABASE_DB')
app.config['DATABASE_PORT'] = os.getenv('DATABASE_PORT')


# Register database close function
app.teardown_appcontext(close_db)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=True)
