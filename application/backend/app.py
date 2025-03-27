<<<<<<< HEAD
from flask import Flask, render_template , request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
import os
=======
import os
from flask import Flask, render_template, g, request, redirect, url_for, session
import mysql.connector
from mysql.connector import Error
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash, check_password_hash

>>>>>>> main

# Load environment variables from .env file
load_dotenv()

app = Flask(__name__, static_folder="../frontend/static", template_folder="../frontend/templates")
<<<<<<< HEAD
app.secret_key = os.getenv("SECRET_KEY")

# Build the database URI using environment variables
db_host = os.getenv("DB_HOST")
db_port = os.getenv("DB_PORT")
db_user = os.getenv("DB_USER")
db_password = os.getenv("DB_PASSWORD")
db_name = os.getenv("DB_NAME")

# SQLAlchemy Database URI format for MySQL using PyMySQL
app.config["SQLALCHEMY_DATABASE_URI"] = f"mysql+pymysql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

# Define a simple User model
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    
    def __repr__(self):
        return f"<User {self.username}>"

# Create tables if they don't exist (run once on startup)
with app.app_context():
    db.create_all()

# Login route
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username").strip()
        password = request.form.get("password").strip()
        
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            session["user"] = user.username
            flash("Logged in successfully!", "success")
            return redirect(url_for("home"))
        else:
            flash("Invalid username or password", "danger")
            return redirect(url_for("login"))
    return render_template("login.html")

# Signup route
@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form.get("username").strip()
        password = request.form.get("password").strip()
        confirm = request.form.get("confirm").strip()

        if not username or not password:
            flash("Please fill out all fields", "danger")
            return redirect(url_for("signup"))
        if password != confirm:
            flash("Passwords do not match", "danger")
            return redirect(url_for("signup"))
        
        existing_user = User.query.filter_by(username=username).first()
        if existing_user:
            flash("Username already exists", "warning")
            return redirect(url_for("signup"))
        
        hashed_password = generate_password_hash(password)
        new_user = User(username=username, password=hashed_password)
        db.session.add(new_user)
        db.session.commit()
        
        flash("Signup successful! Please log in.", "success")
        return redirect(url_for("login"))
    return render_template("signup.html")

# Logout route
@app.route("/logout")
def logout():
    session.pop("user", None)
    flash("Logged out successfully!", "info")
    return redirect(url_for("home"))
=======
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
>>>>>>> main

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

@app.route('/index')
def index():
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        # Check user in the database
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
        user = cursor.fetchone()
        cursor.close()
        conn.close()

        if user and check_password_hash(user['password'], password):
            # Valid credentials
            session['user_id'] = user['id']
            session['email'] = user['email']
            return render_template('home.html')
        else:
            # Invalid credentials
            return render_template('login.html', error="Invalid email or password.")

    # If GET request, just show the login form
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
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
        except mysql.connector.Error as err:
            # Handle duplicate email or other DB errors
            print("DB Error:", err)
            return render_template('register.html', error="Registration error.")
        finally:
            cursor.close()
            conn.close()

        # Redirect to login or home after successful registration
        return redirect(url_for('login'))

    # If GET request, just show the register form
    return render_template('register.html')


@app.route('/yuvraj')
def yuvraj():
    return render_template('yuvraj.html')

@app.route('/daejun')
def daejun():
    return render_template('daejun.html')

@app.route('/kenderick')
def kenderick():
    return render_template('kenderick.html')

@app.route('/ivan')
def ivan():
    return render_template('ivan.html')

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
