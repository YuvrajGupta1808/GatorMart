from flask import Blueprint, render_template, request, session, redirect, url_for, jsonify
from utils.db import get_db

dashboard_bp = Blueprint('dashboard', __name__, url_prefix='/dashboard')

@dashboard_bp.route('/')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
        
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    
    # Get messages
    cursor.execute("""
        SELECT 
            m.id,
            m.sender_id,
            m.receiver_id,
            sender.email AS sender_email,
            i.id AS item_id,
            i.title AS item_title,
            i.image_path AS item_image,
            m.content,
            m.sent_at,
            m.is_read
        FROM messages m
        JOIN users sender ON m.sender_id = sender.id 
        JOIN items i ON m.item_id = i.id
        WHERE m.receiver_id = %s OR m.sender_id = %s
        ORDER BY m.sent_at DESC
    """, (session['user_id'], session['user_id']))
    
    messages = cursor.fetchall()
    
    # Get listings
    cursor.execute("""
        SELECT items.*, categories.name AS category_name
        FROM items
        JOIN categories ON items.category_id = categories.id
        WHERE items.user_id = %s
        ORDER BY items.posted_at DESC
    """, (session['user_id'],))
    
    listings = cursor.fetchall()
    cursor.close()
    
    return render_template('dashboard.html', 
                         listings=listings,
                         messages=messages,
                         active_tab='messages')

@dashboard_bp.route('/create_listing', methods=['GET', 'POST'])
def create_listing():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
        
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    
    try:
        # Get categories for the form
        cursor.execute("SELECT * FROM categories")
        categories = cursor.fetchall()
        
        # Initialize empty messages list to prevent JSON serialization error
        messages = []
        
        if request.method == 'POST':
            title = request.form['title']
            description = request.form['description']
            price = float(request.form['price'])
            category_id = int(request.form['category'])
            
            cursor.execute("""
                INSERT INTO items (title, description, price, category_id, user_id)
                VALUES (%s, %s, %s, %s, %s)
            """, (title, description, price, category_id, session['user_id']))
            
            conn.commit()
            return redirect(url_for('dashboard.dashboard'))
            
        return render_template('create_listing.html', 
                             categories=categories,
                             messages=messages)  # Pass empty messages list
                             
    except Exception as e:
        print(f"Error creating listing: {e}")
        return render_template('create_listing.html', 
                             error="Error creating listing",
                             messages=[])  # Pass empty messages list on error
    finally:
        cursor.close()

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

@dashboard_bp.route('/send_message', methods=['POST'])
def send_message():
    if 'user_id' not in session:
        return jsonify({'error': 'Please login first'}), 401
        
    sender_id = session['user_id']
    receiver_id = request.form.get('receiver_id')
    item_id = request.form.get('item_id')
    content = request.form.get('content')
    
    if not all([receiver_id, item_id, content]):
        return jsonify({'error': 'Missing required fields'}), 400
        
    conn = get_db()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            INSERT INTO messages 
            (sender_id, receiver_id, item_id, content, sent_at, is_read)
            VALUES (%s, %s, %s, %s, NOW(), 0)
        """, (sender_id, receiver_id, item_id, content))
        conn.commit()
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        cursor.close()