from flask import Blueprint, render_template, request, abort
from utils.db import get_db
import mysql.connector
from mysql.connector import Error

product_bp = Blueprint('product', __name__)

@product_bp.route('/product/<int:product_id>', methods=['GET'])
def product_detail(product_id):
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT
            i.*,
            u.id   AS seller_id,
            u.email AS seller_email,
            c.name AS category_name
        FROM items i
        LEFT JOIN users u ON i.user_id = u.id
        LEFT JOIN categories c ON i.category_id = c.id
        WHERE i.id = %s
    """, (product_id,))
    
    product = cursor.fetchone()
    cursor.close()
    conn.close()

    if not product:
        abort(404)

    return render_template('product.html', product=product)


@product_bp.route('/sort/<sort_by>')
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
