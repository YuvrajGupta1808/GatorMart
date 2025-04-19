from flask import Blueprint, render_template, request, redirect, url_for
from routes.utility import get_db  # Changed from utils.db to utility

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
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM items WHERE title LIKE %s", ('%' + search_query + '%',))
        items = cursor.fetchall()
        cursor.close()
        conn.close()
        return render_template('home.html', items=items, search_query=search_query)
    else:
        return redirect(url_for('home'))

@items_bp.route('/item/<int:item_id>')
def item_detail(item_id):
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM items WHERE id = %s", (item_id,))
    item = cursor.fetchone()
    cursor.close()
    conn.close()
    
    if item:
        return render_template('home.html', item=item)
    else:
        return "Item not found", 40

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
