"""
File:     password.py
Project:  Gator Mart Marketplace
Author:   Yuvraj Gupta, Dae’juan Graham, Felix-James Okugbe, Ivan Wu, Kenderick Zhang
Course:   Team 5 - CSC648-03 Software Engineering, SFSU Spring 2025
Purpose:  Provides functions to validate password strength and generate strong random passwords.
"""
import re
from random import choice
import string

def validate_password(password):
    """
    Validate password strength
    Returns (bool, str): (is_valid, error_message)
    """
    if len(password) < 8:
        return False, "Password must be at least 8 characters long"
    
    if not re.search(r"[A-Z]", password):
        return False, "Password must contain at least one uppercase letter"
    
    if not re.search(r"[a-z]", password):
        return False, "Password must contain at least one lowercase letter"
    
    if not re.search(r"\d", password):
        return False, "Password must contain at least one number"
    
    if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", password):
        return False, "Password must contain at least one special character"
    
    return True, ""

def generate_strong_password():
    """
    Generate a strong password that meets all requirements
    """
    length = 12
    uppercase = string.ascii_uppercase
    lowercase = string.ascii_lowercase
    digits = string.digits
    special = "!@#$%^&*(),.?\":{}|<>"
    
    # Ensure at least one of each required character type
    password = [
        choice(uppercase),
        choice(lowercase),
        choice(digits),
        choice(special)
    ]
    
    # Fill the rest with random characters
    all_chars = uppercase + lowercase + digits + special
    password.extend(choice(all_chars) for _ in range(length - 4))
    
    # Shuffle the password
    password = list(password)
    from random import shuffle
    shuffle(password)
    
    return ''.join(password)