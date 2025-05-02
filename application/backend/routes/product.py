from flask import Blueprint, render_template, request, abort
from utils.db import get_db

product_bp = Blueprint('product', __name__)

@product_bp.route('/product/<int:product_id>', methods=['GET', 'POST'])
def product_detail(product_id):
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    
    cursor.execute("""
        SELECT items.*, categories.name AS category_name, users.email AS seller_email
        FROM items
        JOIN categories ON items.category_id = categories.id
        JOIN users ON items.seller_id = users.id
        WHERE items.id = %s
    """, (product_id,))
    
    item = cursor.fetchone()
    cursor.close()
    
    if not item:
        abort(404)
        
    return render_template('product_detail.html', item=item)

@product_bp.route('/sort/<sort_by>')
def sort_items(sort_by):
    valid_sorts = {
        'price_asc': 'price ASC',
        'price_desc': 'price DESC',
        'date_new': 'posted_at DESC',
        'date_old': 'posted_at ASC'
    }
    
    if sort_by not in valid_sorts:
        abort(400)
        
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    
    cursor.execute(f"""
        SELECT items.*, categories.name AS category_name
        FROM items
        JOIN categories ON items.category_id = categories.id
        ORDER BY {valid_sorts[sort_by]}
    """)
    
    items = cursor.fetchall()
    cursor.close()
    
    return render_template('home.html', items=items)