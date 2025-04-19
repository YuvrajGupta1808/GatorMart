import re
import random
import string
from flask import g, current_app
import mysql.connector
from mysql.connector import Error

def generate_strong_password():
    """Generate a random password that meets all requirements"""
    lowercase = string.ascii_lowercase
    uppercase = string.ascii_uppercase
    digits = string.digits
    special = "!@#$%^&*(),.?\":{}|<>"
    
    # Ensure at least one of each required character type
    password = [
        random.choice(lowercase),
        random.choice(uppercase),
        random.choice(digits),
        random.choice(special)
    ]
    
    # Add additional random characters to reach minimum length
    remaining_length = 8  # You can adjust this
    all_chars = lowercase + uppercase + digits + special
    password.extend(random.choice(all_chars) for _ in range(remaining_length))
    
    # Shuffle the password characters
    random.shuffle(password)
    return ''.join(password)

def validate_password(password):
    """Validate password strength"""
    if len(password) < 6:
        return False, "Password must be at least 6 characters long"
    
    if ' ' in password:
        return False, "Password must not contain spaces"
    
    if not re.search(r"[a-z]", password):
        return False, "Password must contain at least one lowercase letter"
    
    if not re.search(r"[A-Z]", password):
        return False, "Password must contain at least one uppercase letter"
    
    if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", password):
        return False, "Password must contain at least one special character"
    
    if not re.search(r"[0-9]", password):
        return False, "Password must contain at least one number"
    
    return True, ""

def get_db():
    """Get database connection. Creates new if none exists."""
    if 'db' not in g:
        try:
            g.db = mysql.connector.connect(
                host=current_app.config['DATABASE_HOST'],
                user=current_app.config['DATABASE_USER'],
                password=current_app.config['DATABASE_PASSWORD'],
                database=current_app.config['DATABASE_DB'],
                port=current_app.config['DATABASE_PORT']
            )
            # Enable autocommit for simpler transaction handling
            g.db.autocommit = True
        except Error as e:
            current_app.logger.error("Database connection failed: %s", e)
            raise
    return g.db

def close_db(e=None):
    """Close database connection if it exists."""
    db = g.pop('db', None)
    if db is not None:
        try:
            db.close()
        except Error as e:
            current_app.logger.error("Error closing database connection: %s", e)