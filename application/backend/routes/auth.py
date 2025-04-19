from flask import Blueprint, render_template, request, session, redirect, url_for
from werkzeug.security import generate_password_hash, check_password_hash
from routes.utility import get_db 
from routes.utility import validate_password, generate_strong_password
import re
import mysql.connector

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        # Validate email format
        if not email or '@sfsu.edu' not in email:
            error = "Please use a valid SFSU email address (@sfsu.edu)"
            return render_template('login.html', error=error)

        if not password:
            error = "Password is required"
            return render_template('login.html', error=error)
    

        # Check user in the database
        with get_db() as conn:
            with conn.cursor(dictionary=True) as cursor:
                cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
                user = cursor.fetchone()

        if not user:
            # User doesn't exist
            error = f"No account found with email: {email}"
            return render_template('login.html', error=error)
        
        if not check_password_hash(user['password'], password):
            # Password doesn't match
            error = "Incorrect password. Please try again"
            return render_template('login.html', error=error)

        # Valid credentials
        session['user_id'] = user['id']
        session['email'] = user['email']
        return redirect(url_for('items.home'))
    
    # GET request - show login form
    return render_template('login.html')

@auth_bp.route('/logout')
def logout():
    session.pop('user_id', None)
    session.pop('email', None)
    return redirect(url_for('home'))



@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        # Validate email format
        if not email or '@sfsu.edu' not in email:
            error = "Please use a valid SFSU email address (@sfsu.edu)"
            return render_template('register.html', error=error)

        # Validate password
        is_valid, error_message = validate_password(password)
        if not is_valid:
            return render_template('register.html', error=error_message)
        
        # Hash the password using Werkzeug
        hashed_password = generate_password_hash(password)

        # Insert user into the database
        conn = get_db()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO users (email, password) VALUES (%s, %s)",
                (email, hashed_password)
            )
            conn.commit()
            return redirect(url_for('items.home'))
        except mysql.connector.Error as err:
            print("DB Error:", err)
            return render_template('register.html', error="Registration error.")
        finally:
            cursor.close()
            conn.close()

    return render_template('register.html')

@auth_bp.route('/generate-password')
def generate_password():
    password = generate_strong_password()
    return {'password': password}