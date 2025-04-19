from flask import Blueprint, render_template, request, redirect, url_for, session
from routes.utility import get_db  
import mysql.connector
from mysql.connector import Error
from routes.utility import detect_category

items_bp = Blueprint('items', __name__)

@items_bp.route('/')
def home():
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM items ORDER BY posted_at DESC")
    items = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('home.html', items=items)

@items_bp.route('/search', methods=['GET', 'POST'])
def search():
    if request.method == 'POST':
        search_query = request.form['search_query']
        category = request.form['category']
        
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        
        if category == 'all':
            cursor.execute(
                "SELECT * FROM items WHERE title LIKE %s ORDER BY posted_at DESC", 
                ('%' + search_query + '%',)
            )
        else:
            cursor.execute(
                "SELECT * FROM items WHERE title LIKE %s AND category = %s ORDER BY posted_at DESC",
                ('%' + search_query + '%', category)
            )
        
        items = cursor.fetchall()
        cursor.close()
        conn.close()
        return render_template('home.html', items=items, search_query=search_query, current_category=category)
    return redirect(url_for('items.home'))

@items_bp.route('/item/<int:item_id>')
def item_detail(item_id):
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    
    try:
        # Increment views
        cursor.execute("UPDATE items SET views = views + 1 WHERE id = %s", (item_id,))
        conn.commit()
        
        # Get item details
        cursor.execute("SELECT * FROM items WHERE id = %s", (item_id,))
        item = cursor.fetchone()
        
        if item:
            return render_template('home.html', item=item)
        else:
            return "Item not found", 404
            
    except mysql.connector.Error as err:
        print("DB Error:", err)
        return "Error loading item", 500
    finally:
        cursor.close()
        conn.close()

@items_bp.route('/category/<category>')
def filter_by_category(category):
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    
    if category.lower() == 'all':
        cursor.execute("SELECT * FROM items ORDER BY posted_at DESC")
    else:
        cursor.execute("SELECT * FROM items WHERE category = %s ORDER BY posted_at DESC", (category,))
    
    items = cursor.fetchall()
    cursor.close()
    conn.close()
    
    return render_template('home.html', items=items, current_category=category)

@items_bp.route('/sort/<sort_by>')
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

@items_bp.route('/create', methods=['POST'])
def create_item():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))

    title = request.form.get('title')
    description = request.form.get('description')
    price = request.form.get('price')
    
    # Automatically detect category
    category = detect_category(title, description)
    
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO items (title, description, price, category, seller_id) VALUES (%s, %s, %s, %s, %s)",
            (title, description, price, category, session['user_id'])
        )
        conn.commit()
        return redirect(url_for('items.home'))
    except mysql.connector.Error as err:
        print("DB Error:", err)
        return render_template('create_item.html', error="Error creating item.")
    finally:
        cursor.close()
        conn.close()
