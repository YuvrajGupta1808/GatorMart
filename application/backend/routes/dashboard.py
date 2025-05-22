"""
File:     dashboard.py
Project:  Gator Mart Marketplace
Author:   Yuvraj Gupta, Dae’juan Graham, Felix-James Okugbe, Ivan Wu, Kenderick Zhang
Course:   Team 5 - CSC648-03 Software Engineering, SFSU Spring 2025
Purpose:  Defines the dashboard Blueprint with routes for displaying user messages and listings, and
handling creation, deletion of listings, and messaging functionality.
"""

# Standard library imports
import os
from datetime import datetime

# Flask imports
from flask import (
    Blueprint, flash, render_template,
    request, session, redirect, url_for,
    jsonify, current_app
)

# Security and database imports
from werkzeug.utils import secure_filename
from mysql.connector import Error
from utils.db import get_db

# Constants for file handling and security
UPLOAD_SUBDIR = "itemsimage"
ALLOWED_EXTS = {"png", "jpg", "jpeg", "gif", "webp", "avif"}

# Define the Blueprint for dashboard routes
dashboard_bp = Blueprint('dashboard', __name__)

# SQL query templates for better organization
INSERT_SQL = """
  INSERT INTO items
    (user_id, category_id, title, description, price, image_path, posted_at)
  VALUES (%s, %s, %s, %s, %s, %s, %s)
"""

def allowed_file(filename):
    ext = filename.rsplit(".", 1)[-1].lower()
    return "." in filename and ext in ALLOWED_EXTS

@dashboard_bp.route('/')
def dashboard():
    user_id = session.get("user_id")
    if not user_id:
        return redirect(url_for('auth.login'))

    conn   = get_db()
    cursor = conn.cursor(dictionary=True)

    # 1) Fetch incoming messages
    cursor.execute("""
        SELECT
          m.id,
          sender.email     AS sender_email,
          i.title          AS item_title,
          i.image_path     AS item_image,
          m.content,
          m.sent_at,
          m.meeting_place,
          m.is_read
        FROM messages m
        JOIN users  sender ON m.sender_id = sender.id
        JOIN items  i      ON m.item_id   = i.id
        WHERE m.receiver_id = %s
        ORDER BY m.sent_at DESC
    """, (user_id,))
    messages = cursor.fetchall()

    # 2) Fetch this user's listings
    cursor.execute("""
        SELECT id, title, price, image_path
          FROM items
         WHERE user_id = %s
         ORDER BY posted_at DESC
    """, (user_id,))
    listings = cursor.fetchall()

    cursor.close()
    return render_template(
        "dashboard.html",
        messages=messages,
        listings=listings,
        active_tab="messages"
    )

@dashboard_bp.route('/create_listing', methods=['GET', 'POST'])
def create_listing():
    """
    Handle creation of new product listings
    Author: Dae'juan Graham
    """
    # Authentication check
    user_id = session.get("user_id")
    if not user_id:
        flash("Please log in to post.", "warning")
        return redirect(url_for("auth.login"))

    # Database setup
    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    # Load categories for dropdown
    cursor.execute("SELECT id, name FROM categories ORDER BY name")
    categories = cursor.fetchall()

    if request.method == "POST":
        # Process form data with validation
        title = request.form["title"].strip()
        price = float(request.form["price"])
        description = request.form["description"].strip()
        cat_id = int(request.form["category"])

        # Handle image upload with security checks
        upload_folder = os.path.join(current_app.static_folder, UPLOAD_SUBDIR)
        os.makedirs(upload_folder, exist_ok=True)

        files = request.files.getlist("images")
        saved = []
        for f in files:
            if f and allowed_file(f.filename):
                fn  = secure_filename(f.filename)
                dst = os.path.join(upload_folder, fn)
                f.save(dst)
                saved.append(f"{UPLOAD_SUBDIR}/{fn}")

        if not saved:
            flash("Upload at least one image.", "danger")
            cursor.close()
            return render_template(
                "create_listing.html",
                categories=categories
            )

        # pick first image
        image_path = saved[0]

        # 4) insert
        params = (
            user_id,
            cat_id,
            title,
            description,
            price,
            image_path,
            datetime.utcnow()
        )
        try:
            cursor.execute(INSERT_SQL, params)
            conn.commit()
            flash("Listing posted!", "success")
            cursor.close()
            return redirect(url_for("main.home"))
        except Error as e:
            conn.rollback()
            dashboard_bp.logger.error("Insert failed: %s", e)
            flash("Server error, try again.", "danger")

    cursor.close()
    return render_template(
        "create_listing.html",
        categories=categories
    )

@dashboard_bp.route("/delete_listing/<int:id>", methods=["POST"])
def delete_listing(id):
    user_id = session.get("user_id")
    if not user_id:
        return redirect(url_for("login"))

    conn = get_db()
    cursor = conn.cursor()
    try:
        # 1) delete all messages tied to this item (no more FK constraint)
        cursor.execute(
            "DELETE FROM messages WHERE item_id = %s",
            (id,)
        )

        # 2) delete the item itself (only if it belongs to the current user)
        cursor.execute(
            "DELETE FROM items WHERE id = %s AND user_id = %s",
            (id, user_id)
        )
        deleted = cursor.rowcount

        conn.commit()

    except Exception as e:
        conn.rollback()
        cursor.close()
        # log e if you have logging
        return jsonify(success=False, error="db_error"), 500

    cursor.close()
    if deleted == 0:
        return jsonify(success=False, error="not_found"), 404

    return jsonify({"success": True})

@dashboard_bp.route('/send_message', methods=['POST'])
def send_message():
    if 'user_id' not in session:
        return jsonify({'error': 'Please login first'}), 401

    sender_id = session['user_id']
    receiver_id = request.form.get('receiver_id')
    item_id = request.form.get('item_id')
    content = request.form.get('content')
    meeting_place = request.form.get('meeting_place')


    if not all([receiver_id, item_id, content, meeting_place]):
        return jsonify({'error': 'Missing required fields'}), 400

    conn = get_db()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            INSERT INTO messages
            (sender_id, receiver_id, item_id, content, meeting_place, sent_at, is_read)
            VALUES (%s, %s, %s, %s, %s, NOW(), 0)
        """, (sender_id, receiver_id, item_id, content, meeting_place))
        conn.commit()
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'error': 'Database error: ' + str(e)}), 500
    finally:
        cursor.close()
