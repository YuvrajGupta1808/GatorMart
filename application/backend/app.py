import os
from flask import Flask, render_template, g, request, redirect, url_for, session
import mysql.connector
from mysql.connector import Error
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash, check_password_hash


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

@app.route('/', methods=['GET', 'POST'])
def home():
    # Retrieve search parameters from the form (if submitted)
    search_query = request.form.get('search_query', '').strip()
    category_filter = request.form.get('category', 'all')
    
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    
    # Build the base query
    query = "SELECT * FROM items JOIN categories ON items.category_id = categories.id"
    filters = []
    params = []
    
    # Add filter for category name if not "all"
    if category_filter and category_filter != 'all':
        filters.append("categories.name = %s")
        params.append(category_filter)

    
    # Add search query filter if provided
    if search_query:
        filters.append("title LIKE %s")
        params.append(f"%{search_query}%")
    
    # Append filters to query if any exist
    if filters:
        query += " WHERE " + " AND ".join(filters)
    
    query += " ORDER BY posted_at DESC"
    
    # Execute the query
    cursor.execute(query, tuple(params))
    items = cursor.fetchall()
    cursor.close()
    conn.close()
    
    return render_template('home.html', items=items, search_query=search_query, category_filter=category_filter)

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
        show_warning = True  # User clicked the send button

    return render_template('product.html', show_warning=show_warning)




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

