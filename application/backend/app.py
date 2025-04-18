import re 
import os
from flask import Flask, render_template, g, request, redirect, url_for, session
import mysql.connector
from mysql.connector import Error 
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash, check_password_hash
import random
import string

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

# Load environment variables from .env file
load_dotenv()

app = Flask(__name__, static_folder="../frontend/static", template_folder="../frontend/templates")
app.secret_key = 'ABC123' 

# Database configuration from environment variables
app.config['DATABASE_HOST'] = os.getenv('DATABASE_HOST')
app.config['DATABASE_USER'] = os.getenv('DATABASE_USER')
app.config['DATABASE_PASSWORD'] = os.getenv('DATABASE_PASSWORD')
app.config['DATABASE_DB'] = os.getenv('DATABASE_DB')
app.config['DATABASE_PORT'] = os.getenv('DATABASE_PORT')

def get_db():
    if 'db' not in g:
        try:
            g.db = mysql.connector.connect(
                host=app.config['DATABASE_HOST'],
                user=app.config['DATABASE_USER'],
                password=app.config['DATABASE_PASSWORD'],
                database=app.config['DATABASE_DB']
            )
        except Error as e:
            app.logger.error("Error connecting to MySQL: %s", e)
            raise e
    return g.db

@app.teardown_appcontext
def close_db(error):
    db = g.pop('db', None)
    if db is not None:
        db.close()

@app.route('/')
def home():
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM items ORDER BY posted_at DESC")
    items = cursor.fetchall()
    cursor.close()
    conn.close()
    db = get_db()
    return render_template('home.html', items=items)

@app.route('/login', methods=['GET', 'POST'])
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
        return redirect(url_for('home'))
    
    # GET request - show login form
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    session.pop('email', None)
    return redirect(url_for('home'))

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

@app.route('/register', methods=['GET', 'POST'])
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
            return redirect(url_for('home'))
        except mysql.connector.Error as err:
            print("DB Error:", err)
            return render_template('register.html', error="Registration error.")
        finally:
            cursor.close()
            conn.close()

    return render_template('register.html')

@app.route('/generate-password')
def generate_password():
    password = generate_strong_password()
    return {'password': password}

@app.route('/search', methods=['GET', 'POST'])
def search():
    if request.method == 'POST':
        search_query = request.form['search_query']
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM items WHERE title LIKE %s", ('%' + search_query + '%',))
        items = cursor.fetchall()
        cursor.close()
        conn.close()
        return render_template('home.html', items=items, search_query=search_query)
    else:
        return redirect(url_for('home'))
      
@app.route('/item/<int:item_id>')
def item_detail(item_id):
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM items WHERE id = %s", (item_id,))
    item = cursor.fetchone()
    cursor.close()
    conn.close()
    
    if item:
        return render_template('item_detail.html', item=item)
    else:
        return "Item not found", 404
    

    
@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/contact')
def contact():
    return render_template('contact.html')
    

@app.route('/index')
def index():
    return render_template('index.html')

@app.route('/yuvraj')
def yuvraj():
    return render_template('yuvraj.html')

@app.route('/daejun')
def daejun():
    return render_template('daejun.html')

@app.route('/felix')
def felix():
    return render_template('felix.html')

@app.route('/kenderick')
def kenderick():
    return render_template('kenderick.html')

@app.route('/ivan')
def ivan():
    return render_template('ivan.html')

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
