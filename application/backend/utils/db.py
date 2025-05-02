from flask import g, current_app
import mysql.connector
from mysql.connector import Error

def get_db():
    if "db" not in g:
        try:
            g.db = mysql.connector.connect(**current_app.config['DB_CONFIG'])
        except Error as e:
            current_app.logger.error("Error connecting to MySQL: %s", e)
            raise
    return g.db

def close_db(e=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()