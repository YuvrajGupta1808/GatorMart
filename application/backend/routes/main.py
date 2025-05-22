from flask import Blueprint, render_template, request
from utils.db import get_db

main_bp = Blueprint('main', __name__)

@main_bp.route('/', methods=['GET', 'POST'])
def home():
    search_query    = request.form.get("search_query", "").strip()
    category_filter = request.form.get("category", "all")

    conn   = get_db()
    cursor = conn.cursor(dictionary=True)

    sql = """
      SELECT items.*, categories.name AS category_name
      FROM items
      JOIN categories ON items.category_id = categories.id
    """
    filters = ["items.islive = '1'"]
    params  = []

    if category_filter != "all":
        filters.append("categories.name = %s")
        params.append(category_filter)

    if search_query:
        filters.append("items.title LIKE %s")
        params.append(f"%{search_query}%")

    if filters:
        sql += " WHERE " + " AND ".join(filters)

    sql += " ORDER BY items.posted_at DESC"

    cursor.execute(sql, tuple(params))
    items = cursor.fetchall()
    cursor.close()

    return render_template(
        "home.html",
        items=items,
        search_query=search_query,
        category_filter=category_filter
    )

@main_bp.route('/index')
def index():
    return render_template('index.html')