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
    error_message = None
    
    try:
        # Get product details with existing conversation check
        cursor.execute("""
            SELECT items.*, categories.name AS category_name, 
                   users.email AS seller_email, users.id AS seller_id,
                   (SELECT COUNT(*) FROM messages 
                    WHERE item_id = items.id 
                    AND ((sender_id = %s AND receiver_id = items.user_id)
                    OR (sender_id = items.user_id AND receiver_id = %s))) as message_count
            FROM items
            JOIN categories ON items.category_id = categories.id
            JOIN users ON items.user_id = users.id
            WHERE items.id = %s
        """, (session.get('user_id'), session.get('user_id'), product_id))
        
        product = cursor.fetchone()
        
        if not product:
            abort(404)
            
        # Get conversation history
        conversation = []
        if session.get('user_id'):
            # Get existing conversation thread
            cursor.execute("""
                SELECT 
                    m.*,
                    sender.email as sender_email,
                    receiver.email as receiver_email,
                    DATE_FORMAT(m.sent_at, '%Y-%m-%d %H:%i') as formatted_time,
                    i.title as item_title
                FROM messages m
                JOIN users sender ON m.sender_id = sender.id
                JOIN users receiver ON m.receiver_id = receiver.id
                JOIN items i ON m.item_id = i.id
                WHERE m.item_id = %s 
                AND (
                    (m.sender_id = %s AND m.receiver_id = %s)
                    OR 
                    (m.sender_id = %s AND m.receiver_id = %s)
                )
                ORDER BY m.sent_at ASC
            """, (product_id, session['user_id'], product['seller_id'], 
                  product['seller_id'], session['user_id']))
            
            conversation = cursor.fetchall()
            print(f"Found {len(conversation)} messages for product {product_id}")
            
            # Mark messages as read
            cursor.execute("""
                UPDATE messages 
                SET is_read = 1 
                WHERE item_id = %s 
                AND receiver_id = %s
                AND is_read = 0
            """, (product_id, session['user_id']))
            conn.commit()
            
        # Handle sending new message
        if request.method == 'POST' and session.get('user_id'):
            message = request.form.get('message')
            if message:
                try:
                    # Check for existing conversation
                    cursor.execute("""
                        SELECT id FROM messages 
                        WHERE item_id = %s 
                        AND ((sender_id = %s AND receiver_id = %s)
                        OR (sender_id = %s AND receiver_id = %s))
                        LIMIT 1
                    """, (product_id, session['user_id'], product['seller_id'],
                          product['seller_id'], session['user_id']))
                    
                    # Insert message into existing thread
                    cursor.execute("""
                        INSERT INTO messages 
                        (sender_id, receiver_id, item_id, content, sent_at, is_read)
                        VALUES (%s, %s, %s, %s, CURRENT_TIMESTAMP, 0)
                    """, (session['user_id'], product['seller_id'], product_id, message))
                    
                    conn.commit()
                    print(f"Message added to conversation for product {product_id}")
                    
                    return redirect(url_for('product.product_detail', product_id=product_id))
                    
                except Exception as e:
                    print(f"Error sending message: {e}")
                    error_message = "Failed to send message"
                    conn.rollback()

        # Get suggestions
        price = float(product['price'])
        suggestions = [
            "Hi! Is this still available?",
            f"Would you accept ${price * 0.9:.2f}?",
            "Can we meet today?",
            "Is the price negotiable?",
            "Can you provide more pictures?"
        ]
        
        return render_template('product.html',
                             product=product,
                             conversation=conversation,
                             suggestions=suggestions,
                             error=error_message)
                             
    except Exception as e:
        print(f"Error: {e}") # Debug log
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