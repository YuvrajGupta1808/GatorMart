from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from routes.utility import get_db, validate_password, generate_strong_password
from itsdangerous import URLSafeTimedSerializer
import re
import mysql.connector

class User(UserMixin):
    def __init__(self, id, email, password):
        self.id = id
        self.email = email
        self.password = password

    def get_id(self):
        return str(self.id)

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('items.home'))

    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        if not email or '@sfsu.edu' not in email:
            return render_template('login.html', error="Please use a valid SFSU email")

        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
        user_data = cursor.fetchone()
        cursor.close()
        conn.close()

        if user_data and check_password_hash(user_data['password'], password):
            user = User(user_data['id'], user_data['email'], user_data['password'])
            login_user(user)
            return redirect(url_for('items.home'))

        return render_template('login.html', error="Invalid email or password")

    return render_template('login.html')

@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('items.home'))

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

def get_reset_token(email):
    serializer = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
    return serializer.dumps(email, salt='password-reset-salt')

def verify_reset_token(token, expiration=3600):
    serializer = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
    try:
        email = serializer.loads(token, salt='password-reset-salt', max_age=expiration)
        return email
    except:
        return None

@auth_bp.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form['email']
        
        if not email or '@sfsu.edu' not in email:
            return render_template('forgot_password.html', 
                                error="Please enter a valid SFSU email address")

        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
        user = cursor.fetchone()
        cursor.close()
        conn.close()

        if user:
            token = get_reset_token(email)
            reset_url = url_for('auth.reset_password', token=token, _external=True)
            # Here you would normally send an email with the reset_url
            # For development, we'll just show it on the page
            return render_template('reset_sent.html', reset_url=reset_url)

        return render_template('forgot_password.html', 
                            error="No account found with that email address")

    return render_template('forgot_password.html')

@auth_bp.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    email = verify_reset_token(token)
    if not email:
        return redirect(url_for('auth.forgot_password'))

    if request.method == 'POST':
        password = request.form['password']
        
        is_valid, error_message = validate_password(password)
        if not is_valid:
            return render_template('reset_password.html', 
                                error=error_message, token=token)

        hashed_password = generate_password_hash(password)
        
        conn = get_db()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "UPDATE users SET password = %s WHERE email = %s",
                (hashed_password, email)
            )
            conn.commit()
            success = True
        except mysql.connector.Error as err:
            print("DB Error:", err)
            success = False
            error_message = "Error resetting password"
        finally:
            cursor.close()
            conn.close()

        if success:
            return render_template('reset_confirmation.html')
        else:
            return render_template('reset_password.html', error=error_message, token=token)

    return render_template('reset_password.html', token=token)