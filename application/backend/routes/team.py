"""
File:     team.py
Project:  Gator Mart Marketplace
Author:   Yuvraj Gupta, Dae’juan Graham, Felix-James Okugbe, Ivan Wu, Kenderick Zhang
Course:   Team 5 - CSC648-03 Software Engineering, SFSU Spring 2025
Purpose:  Defines the team Blueprint with routes for rendering individual team member pages.
"""

from flask import Blueprint, render_template

team_bp = Blueprint('team', __name__)

@team_bp.route('/yuvraj')
def yuvraj():
    return render_template('yuvraj.html')

@team_bp.route('/daejun')
def daejun():
    return render_template('daejun.html')

@team_bp.route('/felix')
def felix():
    return render_template('felix.html')

@team_bp.route('/kenderick')
def kenderick():
    return render_template('kenderick.html')

@team_bp.route('/ivan')
def ivan():
    return render_template('ivan.html')