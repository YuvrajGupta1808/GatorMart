from flask import Blueprint, render_template, request, abort, session, redirect, url_for, jsonify
from utils.db import get_db
from decimal import Decimal

product_bp = Blueprint('product', __name__)

@product_bp.route('/product/<int:product_id>', methods=['GET', 'POST'])
def product_detail(product_id):
    if request.method == 'POST' and not session.get('user_id'):
        return redirect(url_for('auth.login'))
        
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    
    try:
        # Get product details
        cursor.execute("""
            SELECT items.*, categories.name AS category_name, 
                   users.email AS seller_email, users.id AS seller_id
            FROM items
            JOIN categories ON items.category_id = categories.id
            JOIN users ON items.user_id = users.id
            WHERE items.id = %s
        """, (product_id,))
        
        product = cursor.fetchone()
        
        if not product:
            abort(404)
        
        # Handle message sending
        if request.method == 'POST' and session.get('user_id'):
            message = request.form.get('message')
            if message:
                try:
                    # Insert message with explicit columns
                    cursor.execute("""
                        INSERT INTO messages 
                        (sender_id, receiver_id, item_id, content, sent_at, is_read)
                        VALUES (%s, %s, %s, %s, CURRENT_TIMESTAMP, 0)
                    """, (session['user_id'], product['seller_id'], product_id, message))
                    
                    # Commit the transaction
                    conn.commit()
                    print(f"Message sent: {cursor.lastrowid}")  # Debug log
                    
                    return redirect(url_for('dashboard.dashboard', active_tab='messages'))
                except Exception as e:
                    print(f"Error sending message: {e}")  # Debug log
                    conn.rollback()
                    
        # Get suggestions when rendering the page
        cursor.execute("""
            SELECT price, category_id 
            FROM items 
            WHERE id = %s
        """, (product_id,))
        
        product_info = cursor.fetchone()
        
        # Convert Decimal to float for price calculation
        price = float(product_info['price'])
        discounted_price = price * 0.9
        
        suggestions = [
            "Hi! Is this still available?",
            f"Would you accept ${discounted_price:.2f}?",
            "Can we meet today?",
            "Is the price negotiable?",
            "Can you provide more pictures?"
        ]
        
        cursor.close()
        return render_template('product.html', 
                             product=product,
                             suggestions=suggestions)
        
    except Exception as e:
        print(f"Database error: {e}")  # Debug log
        conn.rollback()
        abort(500)
    finally:
        cursor.close()
        conn.close()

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

@product_bp.route('/suggestions/<int:product_id>')
def get_suggestions(product_id):
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    
    # Get product details for price-based suggestions
    cursor.execute("""
        SELECT price, category_id 
        FROM items 
        WHERE id = %s
    """, (product_id,))
    
    product = cursor.fetchone()
    
    if not product:
        return jsonify([])
        
    # Generate contextual suggestions
    suggestions = [
        "Hi! Is this still available?",
        f"Would you accept ${product['price'] * 0.9:.2f}?",
        "Can we meet today?",
        "Is the price negotiable?",
        "Can you provide more pictures?",
    ]
    
    # Add category-specific suggestions
    category_suggestions = {
        1: ["Does it come with original packaging?", "What's the condition?"],
        2: ["How old is this item?", "Any signs of wear?"],
        3: ["What size is this?", "Is it still in good condition?"],
        4: ["Can you measure the dimensions?", "Are there any defects?"]
    }
    
    if product['category_id'] in category_suggestions:
        suggestions.extend(category_suggestions[product['category_id']])
    
    cursor.close()
    return jsonify(suggestions)