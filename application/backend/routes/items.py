from flask import Blueprint, render_template, request, redirect, url_for, session, current_app
from routes.utility import get_db
import mysql.connector
from mysql.connector import Error
from routes.utility import detect_category
from contextlib import contextmanager

items_bp = Blueprint('items', __name__)

@contextmanager
def get_cursor(dictionary=True):
    """Context manager for database cursor"""
    conn = get_db()
    cursor = conn.cursor(dictionary=dictionary)
    try:
        yield cursor
        conn.commit()
    except mysql.connector.Error as err:
        conn.rollback()
        current_app.logger.error(f"Database error: {err}")
        raise
    finally:
        cursor.close()
        conn.close()

@items_bp.route('/')
def home():
    try:
        with get_cursor() as cursor:
            cursor.execute("SELECT * FROM items ORDER BY posted_at DESC")
            items = cursor.fetchall()
        return render_template('home.html', items=items)
    except mysql.connector.Error:
        return "Error loading items", 500

@items_bp.route('/search', methods=['GET', 'POST'])
def search():
    if request.method == 'POST':
        search_query = request.form['search_query']
        category = request.form['category']
        
        try:
            with get_cursor() as cursor:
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
            return render_template('home.html', 
                                items=items, 
                                search_query=search_query, 
                                current_category=category)
        except mysql.connector.Error:
            return "Error searching items", 500
    return redirect(url_for('items.home'))

@items_bp.route('/item/<int:item_id>')
def item_detail(item_id):
    try:
        with get_cursor() as cursor:
            # Increment views
            cursor.execute("UPDATE items SET views = views + 1 WHERE id = %s", (item_id,))
            
            # Get item details
            cursor.execute("SELECT * FROM items WHERE id = %s", (item_id,))
            item = cursor.fetchone()
            
            if item:
                return render_template('home.html', item=item)
            return "Item not found", 404
    except mysql.connector.Error:
        return "Error loading item", 500

@items_bp.route('/category/<category>')
def filter_by_category(category):
    try:
        with get_cursor() as cursor:
            if category.lower() == 'all':
                cursor.execute("SELECT * FROM items ORDER BY posted_at DESC")
            else:
                cursor.execute(
                    "SELECT * FROM items WHERE category = %s ORDER BY posted_at DESC", 
                    (category,)
                )
            items = cursor.fetchall()
        return render_template('home.html', items=items, current_category=category)
    except mysql.connector.Error:
        return "Error filtering items", 500

@items_bp.route('/sort/<sort_by>')
def sort_items(sort_by):
    valid_sorts = {
        'price-low-high': 'price ASC',
        'price-high-low': 'price DESC',
        'popularity': 'views DESC',
        'newest': 'posted_at DESC'
    }
    
    sort_order = valid_sorts.get(sort_by, valid_sorts['newest'])
    
    try:
        with get_cursor() as cursor:
            cursor.execute(f"SELECT * FROM items ORDER BY {sort_order}")
            items = cursor.fetchall()
        return render_template('home.html', items=items, current_sort=sort_by)
    except mysql.connector.Error:
        return "Error sorting items", 500

@items_bp.route('/create', methods=['POST'])
def create_item():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))

    title = request.form.get('title')
    description = request.form.get('description')
    price = request.form.get('price')
    category = detect_category(title, description)
    
    try:
        with get_cursor() as cursor:
            cursor.execute(
                """INSERT INTO items (title, description, price, category, seller_id) 
                   VALUES (%s, %s, %s, %s, %s)""",
                (title, description, price, category, session['user_id'])
            )
        return redirect(url_for('items.home'))
    except mysql.connector.Error:
        return render_template('create_item.html', error="Error creating item.")
