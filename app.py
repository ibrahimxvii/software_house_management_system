"""
Imora Software House Management System
Main Flask Application 
"""

from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
import sqlite3
import os
from datetime import datetime
from functools import wraps

import utils.transport
import utils.session
# Initialize Flask App
app = Flask(__name__)
app.secret_key = 'imora_secret_key_2024_secure_random_string_xyz123'

# Database Configuration
DATABASE = 'database.db'

# =============================================================================
# DATABASE HELPER FUNCTIONS
# =============================================================================

def get_db_connection():
    """Create and return a database connection with row factory."""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_database():
    """
    Initialize database with all required tables.
    Creates tables if they don't exist and inserts default admin.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Create contact_messages table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS contact_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            subject TEXT NOT NULL,
            message TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create users table for authentication
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT DEFAULT 'admin'
        )
    ''')
    
    # Create chatbot_logs table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS chatbot_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_message TEXT NOT NULL,
            bot_response TEXT NOT NULL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Insert default admin user if not exists
    cursor.execute('SELECT * FROM users WHERE username = ?', ('admin',))
    if not cursor.fetchone():
        cursor.execute('''
            INSERT INTO users (username, password, role) 
            VALUES (?, ?, ?)
        ''', ('admin', 'admin123', 'admin'))
        print("Default admin created: username='admin', password='admin123'")
    
    conn.commit()
    conn.close()
    print("Database initialized successfully!")

# =============================================================================
# AUTHENTICATION DECORATORS
# =============================================================================

def login_required(f):
    """Decorator to protect routes that require authentication."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login to access this page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# =============================================================================
# ERROR HANDLERS
# =============================================================================

@app.errorhandler(404)
def not_found_error(error):
    """Handle 404 errors."""
    return render_template('404.html'), 404

# =============================================================================
# PUBLIC ROUTES
# =============================================================================

@app.route('/')
def index():
    """Home page route."""
    return render_template('index.html')

@app.route('/about')
def about():
    """About page route."""
    return render_template('about.html')

@app.route('/services')
def services():
    """Services page route."""
    return render_template('services.html')

@app.route('/portfolio')
def portfolio():
    """Portfolio page route."""
    return render_template('portfolio.html')

@app.route('/contact', methods=['GET', 'POST'])
def contact():
    """
    Contact page route.
    GET: Display contact form
    POST: Process form submission and save to database
    """
    if request.method == 'POST':
        # Get form data
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        subject = request.form.get('subject', '').strip()
        message = request.form.get('message', '').strip()
        
        # Validation
        if not all([name, email, subject, message]):
            flash('All fields are required!', 'danger')
            return redirect(url_for('contact'))
        
        if '@' not in email or '.' not in email:
            flash('Please enter a valid email address!', 'danger')
            return redirect(url_for('contact'))
        
        # Save to database
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO contact_messages (name, email, subject, message)
                VALUES (?, ?, ?, ?)
            ''', (name, email, subject, message))
            conn.commit()
            conn.close()
            
            flash('Thank you! Your message has been sent successfully.', 'success')
            return redirect(url_for('contact'))
            
        except Exception as e:
            flash('An error occurred. Please try again later.', 'danger')
            return redirect(url_for('contact'))
    
    return render_template('contact.html')

@app.route('/chatbot')
def chatbot():
    """Chatbot page route."""
    return render_template('chatbot.html')

@app.route('/delete-message/<int:id>', methods=['POST'])
@login_required
def delete_message(id):
    """
    Delete a contact message by ID.
    Protected by login_required decorator.
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Check if message exists
        cursor.execute('SELECT * FROM contact_messages WHERE id = ?', (id,))
        message = cursor.fetchone()
        
        if not message:
            flash('Message not found.', 'danger')
            return redirect(url_for('dashboard'))
        
        # Delete the message
        cursor.execute('DELETE FROM contact_messages WHERE id = ?', (id,))
        conn.commit()
        conn.close()
        
        flash('Message deleted successfully.', 'success')
        return redirect(url_for('dashboard'))
        
    except Exception as e:
        flash('An error occurred while deleting the message.', 'danger')
        return redirect(url_for('dashboard'))

# =============================================================================
# CHATBOT API
# =============================================================================

@app.route('/chat', methods=['POST'])
def chat():
    """
    Chatbot API endpoint.
    Processes user message and returns appropriate response.
    Logs conversation to database.
    """
    data = request.get_json()
    user_message = data.get('message', '').lower().strip()
    
    # Rule-based response logic
    if 'service' in user_message or 'services' in user_message:
        bot_response = """🚀 <strong>Our Services:</strong><br>
        • Web Development (React, Vue, Flask)<br>
        • Mobile App Development (iOS & Android)<br>
        • AI & Machine Learning Solutions<br>
        • Cloud Deployment (AWS, Azure, GCP)<br>
        • UI/UX Design & Prototyping"""
    
    elif 'time' in user_message or 'timing' in user_message or 'hour' in user_message or 'open' in user_message:
        bot_response = """🕒 <strong>Office Hours:</strong><br>
        Monday - Friday: 9:00 AM - 6:00 PM<br>
        Saturday: 10:00 AM - 2:00 PM<br>
        Sunday: Closed"""
    
    elif 'contact' in user_message or 'email' in user_message or 'phone' in user_message:
        bot_response = """📞 <strong>Contact Us:</strong><br>
        Email: info@imora.com<br>
        Phone: +92 300 1234567<br>
        Support: support@imora.com"""
    
    elif 'location' in user_message or 'address' in user_message or 'where' in user_message:
        bot_response = """📍 <strong>Our Location:</strong><br>
        Imora Software House<br>
        Sarhad University<br>
        Ring Road, Peshawar <br>
        Pakistan"""
    
    elif 'price' in user_message or 'cost' in user_message or 'quote' in user_message:
        bot_response = """💰 <strong>Pricing:</strong><br>
        We offer custom quotes based on project requirements.<br>
        Contact us at sales@imora.com for a free consultation!"""
    
    elif 'hello' in user_message or 'hi' in user_message or 'hey' in user_message:
        bot_response = """👋 Hello! Welcome to Imora Software House!<br>
        How can I assist you today? Ask me about:<br>
        • Our Services<br>
        • Office Hours<br>
        • Contact Info<br>
        • Location"""
    
    elif 'help' in user_message:
        bot_response = """❓ <strong>I can help you with:</strong><br>
        • Information about our services<br>
        • Office working hours<br>
        • Contact details and location<br>
        • Project inquiries and quotes<br><br>
        Just type your question!"""
    
    else:
        bot_response = """🤔 I'm not sure I understand.<br>
        Try asking about:<br>
        • Services we offer<br>
        • Office hours/timing<br>
        • Contact information<br>
        • Our location<br>
        • Pricing/quotes<br><br>
        Or type 'help' for assistance!"""
    
    # Log to database
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO chatbot_logs (user_message, bot_response)
            VALUES (?, ?)
        ''', (user_message, bot_response))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Error logging chat: {e}")
    
    return jsonify({'response': bot_response})

# =============================================================================
# AUTHENTICATION ROUTES
# =============================================================================

@app.route('/login', methods=['GET', 'POST'])
def login():
    """
    Admin login route.
    Validates credentials against database and creates session.
    """
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        
        if not username or not password:
            flash('Please enter both username and password.', 'danger')
            return redirect(url_for('login'))
        
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE username = ? AND password = ?', 
                      (username, password))
        user = cursor.fetchone()
        conn.close()
        
        if user:
            session['user_id'] = user['id']
            session['username'] = user['username']
            flash(f'Welcome back, {user["username"]}!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password.', 'danger')
            return redirect(url_for('login'))
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    """Logout route - clears session."""
    session.clear()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('login'))

# =============================================================================
# PROTECTED ROUTES (ADMIN)
# =============================================================================

@app.route('/dashboard')
@login_required
def dashboard():
    """
    Admin dashboard route.
    Displays all contact messages from database.
    Protected by login_required decorator.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM contact_messages ORDER BY created_at DESC')
    messages = cursor.fetchall()
    conn.close()
    
    return render_template('dashboard.html', messages=messages)

# =============================================================================
# APPLICATION ENTRY POINT
# =============================================================================

if __name__ == '__main__':
    # Initialize database before starting server
    init_database()
    # Run the application
    app.run(debug=True, host='0.0.0.0', port=5000)