from flask import Blueprint, render_template, request, session, redirect, url_for
from utils.db import get_db

dashboard_bp = Blueprint('dashboard', __name__, url_prefix='/dashboard')

@dashboard_bp.route('/')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
        
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    
    cursor.execute("""
        SELECT items.*, categories.name AS category_name
        FROM items
        JOIN categories ON items.category_id = categories.id
        WHERE items.seller_id = %s
        ORDER BY items.posted_at DESC
    """, (session['user_id'],))
    
    listings = cursor.fetchall()
    cursor.close()
    
    return render_template('dashboard.html', listings=listings)

@dashboard_bp.route('/create_listing', methods=['GET', 'POST'])
def create_listing():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
        
    if request.method == 'POST':
        title = request.form['title']
        description = request.form['description']
        price = float(request.form['price'])
        category_id = int(request.form['category'])
        
        conn = get_db()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                INSERT INTO items (title, description, price, category_id, seller_id)
                VALUES (%s, %s, %s, %s, %s)
            """, (title, description, price, category_id, session['user_id']))
            
            conn.commit()
            return redirect(url_for('dashboard.dashboard'))
        except Exception as e:
            print(f"Error creating listing: {e}")
            return render_template('create_listing.html', error="Error creating listing")
        finally:
            cursor.close()
            
    # GET request - show form
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM categories")
    categories = cursor.fetchall()
    cursor.close()
    
    return render_template('create_listing.html', categories=categories)

@dashboard_bp.route('/delete_listing/<int:id>')
def delete_listing(id):
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
        
    conn = get_db()
    cursor = conn.cursor()
    
    # Verify ownership before deleting
    cursor.execute("""
        DELETE FROM items 
        WHERE id = %s AND seller_id = %s
    """, (id, session['user_id']))
    
    conn.commit()
    cursor.close()
    
    return redirect(url_for('dashboard.dashboard'))