from flask import Blueprint, render_template

pages_bp = Blueprint('pages', __name__)

def about():
    return render_template('about.html')

@pages_bp.route('/contact')
def contact():
    return render_template('contact.html')
    

@pages_bp.route('/index')
def index():
    return render_template('index.html')

@pages_bp.route('/yuvraj')
def yuvraj():
    return render_template('yuvraj.html')

@pages_bp.route('/daejun')
def daejun():
    return render_template('daejun.html')

@pages_bp.route('/felix')
def felix():
    return render_template('felix.html')

@pages_bp.route('/kenderick')
def kenderick():
    return render_template('kenderick.html')

@pages_bp.route('/ivan')
def ivan():
    return render_template('ivan.html')
