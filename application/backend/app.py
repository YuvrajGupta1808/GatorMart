import os
import random
import re
import string
from flask import (
    Flask, render_template, request,
    redirect, url_for, session, g, jsonify
)
import mysql.connector
from mysql.connector import Error
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash, check_password_hash

# Load environment variables from .env
load_dotenv()

app = Flask(
    __name__,
    static_folder="../frontend/static",
    template_folder="../frontend/templates"
)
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
    lowercase = string.ascii_lowercase
    uppercase = string.ascii_uppercase
    digits = string.digits
    special = "!@#$%^&*(),.?\":{}|<>"
    password = [
        random.choice(lowercase),
        random.choice(uppercase),
        random.choice(digits),
        random.choice(special)
    ]
    remaining_length = 8
    all_chars = lowercase + uppercase + digits + special
    password.extend(random.choice(all_chars) for _ in range(remaining_length))
    random.shuffle(password)
    return ''.join(password)

def validate_password(password):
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
        if not email or '@sfsu.edu' not in email:
            return render_template('login.html', error="Please use a valid SFSU email address (@sfsu.edu)")
        if not password:
            return render_template('login.html', error="Password is required")

        with get_db() as conn:
            with conn.cursor(dictionary=True) as cursor:
                cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
                user = cursor.fetchone()

        if not user:
            return render_template('login.html', error=f"No account found with email: {email}")
        if not check_password_hash(user['password'], password):
            return render_template('login.html', error="Incorrect password. Please try again")

        session['user_id'] = user['id']
        session['email'] = user['email']
        session['display_name'] = user['display_name']
        return redirect(url_for('home'))

    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('home'))

# Password generation is redundant. Tell yuvraj to remove...
# Registration now takes name
# Fixed issue with password entry reloads page without telling user what issue was...


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        display_name = request.form['display_name']

        if not email or '@sfsu.edu' not in email:
            return render_template('register.html', error="Please use a valid SFSU email address (@sfsu.edu)")
        if password != confirm_password:
            return render_template('register.html', error="Passwords do not match.")

        is_valid, error_message = validate_password(password)
        if not is_valid:
            return render_template('register.html', error=error_message)

        hashed_password = generate_password_hash(password)

        conn = get_db()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO users (email, password, display_name) VALUES (%s, %s, %s)",
                (email, hashed_password, display_name)
            )
            conn.commit()
            return redirect(url_for('home', registered='true'))
        except mysql.connector.Error as err:
            app.logger.exception("DB Error:")
            return render_template('register.html', error="Registration error.")
        finally:
            cursor.close()
            conn.close()

    return render_template('register.html')


# Someone should delete this 
@app.route('/generate-password')
def generate_password():
    password = generate_strong_password()
    return {'password': password}



# NEW: Dashboard that actually works 
@app.route("/dashboard")
def dashboard():
    user_id = session.get("user_id")
    if not user_id:
        return redirect(url_for("login"))

    conn   = get_db()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            m.id,
            sender.display_name AS sender_name,
            sender.email        AS sender_email,
            i.title             AS item_title,
            i.image_path        AS item_image,
            m.content,
            m.sent_at,
            m.is_read,
            m.receiver_id,
            m.sender_id,
            CASE WHEN m.sender_id = %s THEN FALSE ELSE TRUE END AS is_buying
        FROM messages m
        JOIN users sender ON m.sender_id = sender.id
        JOIN items i ON m.item_id = i.id
        WHERE m.sender_id = %s OR m.receiver_id = %s
        ORDER BY m.sent_at DESC
    """, (user_id, user_id, user_id))
    messages = cursor.fetchall()

    cursor.execute("""
        SELECT id, title, price, image_path
        FROM items
        WHERE user_id = %s
        ORDER BY posted_at DESC
    """, (user_id,))
    listings = cursor.fetchall()

    cursor.close()

    return render_template("dashboard.html", messages=messages, listings=listings, session=session)


# Why not. Message functionality may use item thumbnails instead nb...
@app.route('/upload_profile_picture', methods=['POST'])
def upload_profile_picture():
    user_id = session.get('user_id')
    if 'profile_picture' not in request.files or not user_id:
        return redirect(url_for('dashboard'))

    file = request.files['profile_picture']
    if file.filename == '':
        return redirect(url_for('dashboard'))

    filename = f"profile_{user_id}.png"
    filepath = os.path.join(app.static_folder, 'IMAGES', filename)
    file.save(filepath)

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET profile_image = %s WHERE id = %s", (f"IMAGES/{filename}", user_id))
    conn.commit()
    cursor.close()

    return redirect(url_for('dashboard'))

@app.route("/create_listing", methods=["GET", "POST"])
def create_listing():
    user_id = session.get("user_id")
    if not user_id:
        return redirect(url_for("login"))

    conn = get_db()
    cursor = conn.cursor(dictionary=True)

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
        JOIN users sender ON m.sender_id = sender.id
        JOIN items i ON m.item_id = i.id
        WHERE m.receiver_id = %s
        ORDER BY m.sent_at DESC
    """, (user_id,))
    messages = cursor.fetchall()

    cursor.execute("""
        SELECT id, title, price, image_path
        FROM items
        WHERE user_id = %s
        ORDER BY posted_at DESC
    """, (user_id,))
    listings = cursor.fetchall()

    cursor.close()

    if request.method == "POST":
        # TODO: implement listing creation logic
        return redirect(url_for("dashboard"))

    return render_template("create_listing.html", messages=messages, listings=listings, active_tab="listings")

@app.route("/delete_listing/<int:id>", methods=["POST"])
def delete_listing(id):
    user_id = session.get("user_id")
    if not user_id:
        return redirect(url_for("login"))

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM items WHERE id = %s AND user_id = %s", (id, user_id))
    conn.commit()
    cursor.close()

    return jsonify({"success": True})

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
            cursor.execute("SELECT * FROM items ORDER BY views DESC")
        else:
            cursor.execute("SELECT * FROM items ORDER BY posted_at DESC")

        items = cursor.fetchall()
        return render_template('home.html', items=items, current_sort=sort_by)
    except mysql.connector.Error as err:
        print("DB Error:", err)
        return "Error sorting items", 500
    finally:
        cursor.close()
        conn.close()

@app.route('/product/<int:product_id>')
def product_detail(product_id):
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM items WHERE id = %s", (product_id,))
    product = cursor.fetchone()
    cursor.close()
    conn.close()

    if not product:
        return "Product not found", 404

    return render_template('product.html', product=product)

@app.route('/product', methods=['GET', 'POST'])
def product():
    show_warning = False
    if request.method == 'POST':
        show_warning = True
    return render_template('product.html', show_warning=show_warning)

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

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
