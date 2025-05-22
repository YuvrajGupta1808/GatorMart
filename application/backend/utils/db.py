"""
File:     db.py
Project:  Gator Mart Marketplace
Author:   Yuvraj Gupta, Dae’juan Graham, Felix-James Okugbe, Ivan Wu, Kenderick Zhang
Course:   Team 5 - CSC648-03 Software Engineering, SFSU Spring 2025
Purpose:  Provides database connection utilities (get_db and close_db) for managing MySQL
connections via Flask's application context.
"""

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