import os
import random
import re
import string
from flask import (
    Flask, render_template, request,
    redirect, url_for, session, g, jsonify
)
from flask import abort
import mysql.connector
from mysql.connector import Error
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash, check_password_hash
from routes.auth import auth_bp
from routes.dashboard import dashboard_bp
from routes.main import main_bp
from routes.product import product_bp
from routes.team import team_bp
from config import Config

# Load environment variables from .env
load_dotenv()

def create_app():
    app = Flask(
        __name__,
        static_folder="../frontend/static",
        template_folder="../frontend/templates"
    )
    app.config.from_object(Config)

    # Register blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(product_bp)
    app.register_blueprint(team_bp)

    return app

app = create_app()

app.secret_key = os.getenv("SECRET_KEY", "ABC123")

# Database configuration
DB_CONFIG = {
    "host":     os.getenv("DATABASE_HOST"),
    "user":     os.getenv("DATABASE_USER"),
    "password": os.getenv("DATABASE_PASSWORD"),
    "database": os.getenv("DATABASE_DB"),
    "port":     int(os.getenv("DATABASE_PORT", 3306)),
}

def get_db():
    if "db" not in g:
        try:
            g.db = mysql.connector.connect(**DB_CONFIG)
        except Error as e:
            app.logger.error("Error connecting to MySQL: %s", e)
            raise
    return g.db

@app.teardown_appcontext
def close_db(exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()

# --- AUTO‑LOGIN FOR DEV ---
@app.before_request
def auto_login():
    # hard‑code user #1 for dashboard testing
    session["user_id"]    = 1
    session["email"]      = "ygupta@sfsu.edu"

# --- PUBLIC ROUTES ---
@app.route("/", methods=["GET", "POST"])
def home():
    search_query    = request.form.get("search_query", "").strip()
    category_filter = request.form.get("category", "all")

    conn   = get_db()
    cursor = conn.cursor(dictionary=True)

    sql = """
      SELECT items.*, categories.name AS category_name
      FROM items
      JOIN categories ON items.category_id = categories.id
    """
    filters = []
    params  = []

    if category_filter != "all":
        filters.append("categories.name = %s")
        params.append(category_filter)

    if search_query:
        filters.append("items.title LIKE %s")
        params.append(f"%{search_query}%")

    if filters:
        sql += " WHERE " + " AND ".join(filters)

    sql += " ORDER BY items.posted_at DESC"

    cursor.execute(sql, tuple(params))
    items = cursor.fetchall()
    cursor.close()

    return render_template(
        "home.html",
        items=items,
        search_query=search_query,
        category_filter=category_filter
    )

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

@app.route("/index")
def index():
    return render_template("index.html")

@app.route("/yuvraj")
def yuvraj():
    return render_template("yuvraj.html")

@app.route("/daejun")
def daejun():
    return render_template("daejun.html")

@app.route("/felix")
def felix():
    return render_template("felix.html")

@app.route("/kenderick")
def kenderick():
    return render_template("kenderick.html")

@app.route("/ivan")
def ivan():
    return render_template("ivan.html")

# --- DASHBOARD ROUTES ---
@app.route("/dashboard")
def dashboard():
    user_id = session.get("user_id")

    conn   = get_db()
    cursor = conn.cursor(dictionary=True)

    # 1) Fetch incoming messages
    cursor.execute("""
        SELECT
          m.id,
          sender.email     AS sender_email,
          i.title          AS item_title,
          i.image_path     AS item_image,
          m.content,
          m.sent_at,
          m.is_read
        FROM messages m
        JOIN users  sender ON m.sender_id = sender.id
        JOIN items  i      ON m.item_id   = i.id
        WHERE m.receiver_id = %s
        ORDER BY m.sent_at DESC
    """, (user_id,))
    messages = cursor.fetchall()

    # 2) Fetch listings created by this user
    cursor.execute("""
        SELECT id, title, price, image_path
          FROM items
         WHERE user_id = %s
         ORDER BY posted_at DESC
    """, (user_id,))
    listings = cursor.fetchall()

    cursor.close()

    return render_template(
        "dashboard.html",
        messages=messages,
        listings=listings,
        active_tab="messages"
    )

@app.route("/create_listing", methods=["GET", "POST"])
def create_listing():
    user_id = session.get("user_id")

    conn   = get_db()
    cursor = conn.cursor(dictionary=True)

    # 1) Incoming messages for sidebar
    cursor.execute("""
        SELECT
          m.id,
          sender.email     AS sender_email,
          i.title          AS item_title,
          i.image_path     AS item_image,
          m.content,
          m.sent_at,
          m.is_read
        FROM messages m
        JOIN users  sender ON m.sender_id = sender.id
        JOIN items  i      ON m.item_id   = i.id
        WHERE m.receiver_id = %s
        ORDER BY m.sent_at DESC
    """, (user_id,))
    messages = cursor.fetchall()

    # 2) Your listings for sidebar
    cursor.execute("""
        SELECT id, title, price, image_path
          FROM items
         WHERE user_id = %s
         ORDER BY posted_at DESC
    """, (user_id,))
    listings = cursor.fetchall()

    cursor.close()

    if request.method == "POST":
        # TODO: process form fields, insert new item into DB...
        return redirect(url_for("dashboard"))

    return render_template(
        "create_listing.html",
        messages=messages,
        listings=listings,
        active_tab="listings"
    )

@app.route("/delete_listing/<int:id>")
def delete_listing(id):
    # TODO: delete from items where id = <id>
    return redirect(url_for("dashboard"))


@app.route('/sort/<sort_by>')
def sort_items(sort_by):
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    
    try:
        if sort_by == 'price-low-high':
            cursor.execute("SELECT * FROM items ORDER BY price ASC")
        elif sort_by == 'price-high-low':
            cursor.execute("SELECT * FROM items ORDER BY price DESC")
        elif sort_by == 'popularity':
            cursor.execute("SELECT * FROM items ORDER BY views DESC")  # Sort by views
        else:  # newest
            cursor.execute("SELECT * FROM items ORDER BY posted_at DESC")
        
        items = cursor.fetchall()
        return render_template('home.html', items=items, current_sort=sort_by)
    
    except mysql.connector.Error as err:
        print("DB Error:", err)
        return "Error sorting items", 500
    finally:
        cursor.close()
        conn.close()

@app.route('/product/<int:product_id>', methods=['GET', 'POST'])
def product_detail(product_id):
    # 1) fetch product + category + seller email
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT
          i.*,
          c.name  AS category_name,
          u.email AS seller_email
        FROM items i
        LEFT JOIN categories c ON i.category_id = c.id
        LEFT JOIN users      u ON i.user_id     = u.id
        WHERE i.id = %s
    """, (product_id,))
    product = cursor.fetchone()
    cursor.close()
    conn.close()

    if not product:
        abort(404)

    # 2) Handle "Send Message" click
    show_warning = False
    if request.method == 'POST':
        # always show warning for now
        show_warning = True

    # 3) Render template with both product data and warning flag
    return render_template('product.html',
                           product=product,
                           show_warning=show_warning)

@app.route('/product', methods=['GET', 'POST'])
def product():
    show_warning = False

    if request.method == 'POST':
        show_warning = True  # User clicked the send button

    return render_template('product.html', show_warning=show_warning)

# --- RUN APP ---
if __name__ == "__main__":
    app = create_app()
    app.run(host="0.0.0.0", port=5000, debug=True)