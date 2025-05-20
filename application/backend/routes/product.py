from flask import Blueprint, render_template, request, abort
from utils.db import get_db
import mysql.connector
from mysql.connector import Error

product_bp = Blueprint('product', __name__)

@product_bp.route('/product/<int:product_id>', methods=['GET', 'POST'])
def product_detail(product_id):
    # 1) fetch product + category + seller email
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT
          i.*,
          c.name  AS category_name,
          u.email AS seller_email,
            u.id    AS seller_id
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

@product_bp.route('/product', methods=['GET', 'POST'])
def product():
    show_warning = False

    if request.method == 'POST':
        show_warning = True  # User clicked the send button

    return render_template('product.html', show_warning=show_warning)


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