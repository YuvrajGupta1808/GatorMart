"""
File:     app.py
Project:  Gator Mart Marketplace
Author:   Yuvraj Gupta, Dae’juan Graham, Felix-James Okugbe, Ivan Wu, Kenderick Zhang
Course:   Team 5 - CSC648-03 Software Engineering, SFSU Spring 2025
Purpose:  Defines the Flask application factory, loads configuration, registers Blueprints,
and sets up database teardown logic.
"""

import os
from flask import Flask, g, redirect, url_for, render_template
from config import Config
from utils.db import get_db

def create_app():
    app = Flask(
        __name__,
        static_folder="../frontend/static",
        template_folder="../frontend/templates"
    )
    # Load SECRET_KEY, DB_CONFIG, MAX_CONTENT_LENGTH, etc.
    app.config.from_object(Config)

    # ---- Register Blueprints ----
    from routes.auth      import auth_bp
    from routes.dashboard import dashboard_bp
    from routes.product   import product_bp
    from routes.team      import team_bp
    from routes.main      import main_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(product_bp)
    app.register_blueprint(team_bp)

    # ---- Teardown / Close DB Connection ----
    @app.teardown_appcontext
    def close_db(exc):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    return app

# --- RUN APP ---
if __name__ == "__main__":
    app = create_app()
    app.run(host="0.0.0.0", port=5000, debug=True)
