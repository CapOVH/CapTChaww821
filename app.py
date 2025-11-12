from flask import Flask, render_template, request, jsonify, session, redirect, url_for, send_from_directory
from flask_cors import CORS
from werkzeug.utils import secure_filename
import sqlite3
import hashlib
import secrets
import base64
import json
from datetime import datetime
import os

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', secrets.token_hex(32))
CORS(app)

# Admin credentials (from environment; set ADMIN_USERNAME and ADMIN_PASSWORD)
ADMIN_USERNAME = os.getenv('ADMIN_USERNAME', 'admin')
ADMIN_PASSWORD = os.getenv('ADMIN_PASSWORD', 'change-me')

# File upload settings
UPLOAD_FOLDER_LUA = 'uploads/luas'
UPLOAD_FOLDER_HTML = 'uploads/htmls'
ALLOWED_LUA_EXTENSIONS = {'lua'}
ALLOWED_HTML_EXTENSIONS = {'html', 'htm'}

app.config['UPLOAD_FOLDER_LUA'] = UPLOAD_FOLDER_LUA
app.config['UPLOAD_FOLDER_HTML'] = UPLOAD_FOLDER_HTML
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Create upload directories
os.makedirs(UPLOAD_FOLDER_LUA, exist_ok=True)
os.makedirs(UPLOAD_FOLDER_HTML, exist_ok=True)

# Database setup
DATABASE = os.getenv('DATABASE_PATH', os.path.join('instance', 'keys.db'))

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                auth_key TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                discord_name TEXT,
                user_id TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.execute('''
            CREATE TABLE IF NOT EXISTS scripts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_auth_key TEXT NOT NULL,
                script_name TEXT NOT NULL,
                script_code TEXT NOT NULL,
                resource_name TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_auth_key) REFERENCES users(auth_key)
            )
        ''')
        
        conn.execute('''
            CREATE TABLE IF NOT EXISTS configs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_auth_key TEXT NOT NULL,
                config_name TEXT NOT NULL,
                keybinds_data TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_auth_key) REFERENCES users(auth_key)
            )
        ''')
        conn.commit()

@app.before_first_request
def ensure_db():
    os.makedirs('instance', exist_ok=True)
    init_db()

# Validate auth key against the CapTcha system
def validate_auth_key(auth_key):
    """
    Validates the auth key by checking against the CapTcha authentication server
    Same validation logic as in CapTcha menu.lua lines 217-247
    """
    import requests
    try:
        # Make request to the same server as in the Lua script
        response = requests.get(f"https://raw.githubusercontent.com/72395839745598327589k/fwefwefwefw/refs/heads/main/keys.txt", timeout=10)
        
        if not response.text or response.text == "":
            return False, None, None
        
        # Parse the response similar to Lua code
        lines = response.text.strip().split('\n')
        
        for i in range(0, len(lines), 4):
            if i >= len(lines):
                break
                
            key = lines[i].strip()
            if key == auth_key:
                discord_name = None
                user_id = None
                expires_at = None
                
                if i + 1 < len(lines):
                    discord_line = lines[i + 1]
                    if discord_line.startswith("Discord:"):
                        discord_name = discord_line.replace("Discord:", "").strip()
                
                if i + 2 < len(lines):
                    id_line = lines[i + 2]
                    if id_line.startswith("ID:"):
                        user_id = id_line.replace("ID:", "").strip()
                
                if i + 3 < len(lines):
                    expires_line = lines[i + 3]
                    if expires_line.startswith("Expires:"):
                        expires_at = expires_line.replace("Expires:", "").strip()
                
                # Check if key is expired (same logic as Lua)
                if expires_at and expires_at != "Never":
                    # For now, assume key is valid. You can add date parsing if needed
                    pass
                
                return True, discord_name, user_id
        
        return False, None, None
    except Exception as e:
        print(f"Error validating auth key: {e}")
        return False, None, None

# Routes
@app.route('/')
def index():
    if 'auth_key' in session:
        return redirect(url_for('dashboard'))
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        data = request.json
        auth_key = data.get('auth_key', '').strip()
        password = data.get('password', '')
        
        if not auth_key or not password:
            return jsonify({'success': False, 'message': 'Auth key and password required'}), 400
        
        # Validate auth key
        is_valid, discord_name, user_id = validate_auth_key(auth_key)
        
        if not is_valid:
            return jsonify({'success': False, 'message': 'Invalid or expired auth key'}), 401
        
        # Check if user already exists
        with get_db() as conn:
            existing_user = conn.execute('SELECT * FROM users WHERE auth_key = ?', (auth_key,)).fetchone()
            if existing_user:
                return jsonify({'success': False, 'message': 'Auth key already registered'}), 400
            
            # Hash password
            password_hash = hashlib.sha256(password.encode()).hexdigest()
            
            # Create user
            conn.execute(
                'INSERT INTO users (auth_key, password_hash, discord_name, user_id) VALUES (?, ?, ?, ?)',
                (auth_key, password_hash, discord_name, user_id)
            )
            conn.commit()
        
        return jsonify({'success': True, 'message': 'Registration successful'})
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        data = request.json
        auth_key = data.get('auth_key', '').strip()
        password = data.get('password', '')
        
        if not auth_key or not password:
            return jsonify({'success': False, 'message': 'Auth key and password required'}), 400
        
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        
        with get_db() as conn:
            user = conn.execute(
                'SELECT * FROM users WHERE auth_key = ? AND password_hash = ?',
                (auth_key, password_hash)
            ).fetchone()
            
            if not user:
                return jsonify({'success': False, 'message': 'Invalid credentials'}), 401
            
            session['auth_key'] = auth_key
            session['discord_name'] = user['discord_name']
            
            return jsonify({'success': True, 'message': 'Login successful'})
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

@app.route('/dashboard')
def dashboard():
    if 'auth_key' not in session:
        return redirect(url_for('login'))
    return render_template('dashboard.html')

@app.route('/api/scripts', methods=['GET'])
def get_scripts():
    """API endpoint for Lua script to fetch user's scripts"""
    auth_key = request.args.get('auth_key', '').strip()
    
    if not auth_key:
        return jsonify({'success': False, 'message': 'Auth key required'}), 400
    
    with get_db() as conn:
        scripts = conn.execute(
            'SELECT id, script_name, script_code, resource_name FROM scripts WHERE user_auth_key = ?',
            (auth_key,)
        ).fetchall()
        
        script_list = []
        for script in scripts:
            # Base64 encode the script for safe transmission
            encoded_code = base64.b64encode(script['script_code'].encode()).decode()
            script_list.append({
                'id': script['id'],
                'name': script['script_name'],
                'code': encoded_code,
                'resource': script['resource_name']
            })
        
        return jsonify({'success': True, 'scripts': script_list})

@app.route('/api/scripts/list', methods=['GET'])
def list_user_scripts():
    """Get list of scripts for logged in user (for dashboard)"""
    if 'auth_key' not in session:
        return jsonify({'success': False, 'message': 'Not authenticated'}), 401
    
    auth_key = session['auth_key']
    
    with get_db() as conn:
        scripts = conn.execute(
            'SELECT id, script_name, resource_name, created_at, updated_at FROM scripts WHERE user_auth_key = ?',
            (auth_key,)
        ).fetchall()
        
        script_list = []
        for script in scripts:
            script_list.append({
                'id': script['id'],
                'name': script['script_name'],
                'resource': script['resource_name'],
                'created_at': script['created_at'],
                'updated_at': script['updated_at']
            })
        
        return jsonify({'success': True, 'scripts': script_list})

@app.route('/api/scripts/create', methods=['POST'])
def create_script():
    if 'auth_key' not in session:
        return jsonify({'success': False, 'message': 'Not authenticated'}), 401
    
    data = request.json
    script_name = data.get('script_name', '').strip()
    script_code = data.get('script_code', '').strip()
    resource_name = data.get('resource_name', '').strip()
    
    if not script_name or not script_code or not resource_name:
        return jsonify({'success': False, 'message': 'All fields required'}), 400
    
    auth_key = session['auth_key']
    
    with get_db() as conn:
        conn.execute(
            'INSERT INTO scripts (user_auth_key, script_name, script_code, resource_name) VALUES (?, ?, ?, ?)',
            (auth_key, script_name, script_code, resource_name)
        )
        conn.commit()
    
    return jsonify({'success': True, 'message': 'Script created successfully'})

@app.route('/api/scripts/raw/<int:script_id>', methods=['GET'])
def get_raw_script(script_id):
    """API endpoint for Lua script to get raw (non-base64) script content"""
    auth_key = request.args.get('auth_key', '').strip()
    
    if not auth_key:
        return jsonify({'success': False, 'message': 'Auth key required'}), 400
    
    with get_db() as conn:
        script = conn.execute(
            'SELECT script_code FROM scripts WHERE id = ? AND user_auth_key = ?',
            (script_id, auth_key)
        ).fetchone()
        
        if not script:
            return jsonify({'success': False, 'message': 'Script not found'}), 404
        
        # Return raw script content (not base64 encoded)
        return script['script_code']

@app.route('/api/scripts/<int:script_id>', methods=['GET'])
def get_script(script_id):
    if 'auth_key' not in session:
        return jsonify({'success': False, 'message': 'Not authenticated'}), 401
    
    auth_key = session['auth_key']
    
    with get_db() as conn:
        script = conn.execute(
            'SELECT * FROM scripts WHERE id = ? AND user_auth_key = ?',
            (script_id, auth_key)
        ).fetchone()
        
        if not script:
            return jsonify({'success': False, 'message': 'Script not found'}), 404
        
        return jsonify({
            'success': True,
            'script': {
                'id': script['id'],
                'name': script['script_name'],
                'code': script['script_code'],
                'resource': script['resource_name']
            }
        })

@app.route('/api/scripts/<int:script_id>', methods=['PUT'])
def update_script(script_id):
    if 'auth_key' not in session:
        return jsonify({'success': False, 'message': 'Not authenticated'}), 401
    
    data = request.json
    script_name = data.get('script_name', '').strip()
    script_code = data.get('script_code', '').strip()
    resource_name = data.get('resource_name', '').strip()
    
    if not script_name or not script_code or not resource_name:
        return jsonify({'success': False, 'message': 'All fields required'}), 400
    
    auth_key = session['auth_key']
    
    with get_db() as conn:
        conn.execute(
            'UPDATE scripts SET script_name = ?, script_code = ?, resource_name = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ? AND user_auth_key = ?',
            (script_name, script_code, resource_name, script_id, auth_key)
        )
        conn.commit()
    
    return jsonify({'success': True, 'message': 'Script updated successfully'})

@app.route('/api/scripts/<int:script_id>', methods=['DELETE'])
def delete_script(script_id):
    if 'auth_key' not in session:
        return jsonify({'success': False, 'message': 'Not authenticated'}), 401
    
    auth_key = session['auth_key']
    
    with get_db() as conn:
        conn.execute('DELETE FROM scripts WHERE id = ? AND user_auth_key = ?', (script_id, auth_key))
        conn.commit()
    
    return jsonify({'success': True, 'message': 'Script deleted successfully'})

# ============================================================
# CONFIG ENDPOINTS
# ============================================================

@app.route('/api/configs', methods=['GET'])
def get_configs():
    """API endpoint for Lua script to fetch user's configs"""
    auth_key = request.args.get('auth_key', '').strip()
    
    if not auth_key:
        return jsonify({'success': False, 'message': 'Auth key required'}), 400
    
    with get_db() as conn:
        configs = conn.execute(
            'SELECT id, config_name, keybinds_data FROM configs WHERE user_auth_key = ?',
            (auth_key,)
        ).fetchall()
        
        config_list = []
        for config in configs:
            config_list.append({
                'id': config['id'],
                'name': config['config_name'],
                'keybinds': config['keybinds_data']
            })
        
        return jsonify({'success': True, 'configs': config_list})

@app.route('/api/configs/create', methods=['GET', 'POST'])
def create_config():
    """Create new config (from Lua menu)"""
    if request.method == 'GET':
        # Support GET requests from MachoWebRequest
        auth_key = request.args.get('auth_key', '').strip()
        config_name = request.args.get('config_name', '').strip()
        keybinds_data = request.args.get('keybinds_data', '').strip()
    else:
        # Support POST from web dashboard
        data = request.json
        auth_key = data.get('auth_key', '').strip()
        config_name = data.get('config_name', '').strip()
        keybinds_data = data.get('keybinds_data', '').strip()
    
    if not auth_key or not config_name or not keybinds_data:
        return jsonify({'success': False, 'message': 'All fields required'}), 400
    
    with get_db() as conn:
        conn.execute(
            'INSERT INTO configs (user_auth_key, config_name, keybinds_data) VALUES (?, ?, ?)',
            (auth_key, config_name, keybinds_data)
        )
        conn.commit()
    
    return jsonify({'success': True, 'message': 'Config created successfully'})

@app.route('/api/configs/update/<int:config_id>', methods=['GET'])
@app.route('/api/configs/<int:config_id>', methods=['PUT'])
def update_config(config_id):
    """Update existing config (from Lua menu)"""
    if request.method == 'GET':
        # Support GET requests from MachoWebRequest
        auth_key = request.args.get('auth_key', '').strip()
        keybinds_data = request.args.get('keybinds_data', '').strip()
    else:
        # Support PUT from web dashboard
        data = request.json
        auth_key = data.get('auth_key', '').strip()
        keybinds_data = data.get('keybinds_data', '').strip()
    
    if not auth_key or not keybinds_data:
        return jsonify({'success': False, 'message': 'All fields required'}), 400
    
    with get_db() as conn:
        conn.execute(
            'UPDATE configs SET keybinds_data = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ? AND user_auth_key = ?',
            (keybinds_data, config_id, auth_key)
        )
        conn.commit()
    
    return jsonify({'success': True, 'message': 'Config updated successfully'})

@app.route('/api/configs/delete/<int:config_id>', methods=['GET'])
@app.route('/api/configs/<int:config_id>', methods=['DELETE'])
def delete_config(config_id):
    """Delete config (from Lua menu)"""
    auth_key = request.args.get('auth_key', '').strip()
    
    if not auth_key:
        return jsonify({'success': False, 'message': 'Auth key required'}), 400
    
    with get_db() as conn:
        conn.execute('DELETE FROM configs WHERE id = ? AND user_auth_key = ?', (config_id, auth_key))
        conn.commit()
    
    return jsonify({'success': True, 'message': 'Config deleted successfully'})

# ============================================================
# ADMIN PANEL
# ============================================================

def allowed_file(filename, allowed_extensions):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed_extensions

@app.route('/nexusisaadmin', methods=['GET'])
def admin_login_page():
    """Admin login page"""
    if 'admin_logged_in' in session:
        return redirect('/nexusisaadmin/dashboard')
    return render_template('admin_login.html')

@app.route('/nexusisaadmin/login', methods=['POST'])
def admin_login():
    """Handle admin login"""
    data = request.json
    username = data.get('username', '')
    password = data.get('password', '')
    
    if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
        session['admin_logged_in'] = True
        return jsonify({'success': True, 'message': 'Login successful'})
    else:
        return jsonify({'success': False, 'message': 'Invalid credentials'}), 401

@app.route('/nexusisaadmin/logout', methods=['GET'])
def admin_logout():
    """Admin logout"""
    session.pop('admin_logged_in', None)
    return redirect('/nexusisaadmin')

@app.route('/nexusisaadmin/dashboard')
def admin_dashboard():
    """Admin dashboard - requires login"""
    if 'admin_logged_in' not in session:
        return redirect('/nexusisaadmin')
    return render_template('admin_dashboard.html')

@app.route('/api/admin/users', methods=['GET'])
def admin_get_all_users():
    """Get all users with their scripts and configs"""
    if 'admin_logged_in' not in session:
        return jsonify({'success': False, 'message': 'Unauthorized'}), 401
    
    with get_db() as conn:
        users = conn.execute('SELECT * FROM users').fetchall()
        
        user_data = []
        for user in users:
            auth_key = user['auth_key']
            
            # Get user's scripts
            scripts = conn.execute(
                'SELECT * FROM scripts WHERE user_auth_key = ?',
                (auth_key,)
            ).fetchall()
            
            # Get user's configs
            configs = conn.execute(
                'SELECT * FROM configs WHERE user_auth_key = ?',
                (auth_key,)
            ).fetchall()
            
            user_data.append({
                'auth_key': auth_key,
                'discord_name': user['discord_name'] or 'N/A',
                'user_id': user['user_id'] or 'N/A',
                'created_at': user['created_at'],
                'scripts': [{
                    'id': s['id'],
                    'name': s['script_name'],
                    'code': s['script_code'],
                    'resource': s['resource_name'],
                    'created_at': s['created_at']
                } for s in scripts],
                'configs': [{
                    'id': c['id'],
                    'name': c['config_name'],
                    'keybinds_data': c['keybinds_data'],
                    'created_at': c['created_at']
                } for c in configs]
            })
        
        return jsonify({'success': True, 'users': user_data})

@app.route('/api/admin/scripts/<int:script_id>', methods=['PUT', 'DELETE'])
def admin_manage_script(script_id):
    """Admin: Edit or delete any script"""
    if 'admin_logged_in' not in session:
        return jsonify({'success': False, 'message': 'Unauthorized'}), 401
    
    if request.method == 'DELETE':
        with get_db() as conn:
            conn.execute('DELETE FROM scripts WHERE id = ?', (script_id,))
            conn.commit()
        return jsonify({'success': True, 'message': 'Script deleted'})
    
    elif request.method == 'PUT':
        data = request.json
        with get_db() as conn:
            conn.execute(
                'UPDATE scripts SET script_name = ?, script_code = ?, resource_name = ? WHERE id = ?',
                (data['script_name'], data['script_code'], data['resource_name'], script_id)
            )
            conn.commit()
        return jsonify({'success': True, 'message': 'Script updated'})

@app.route('/api/admin/configs/<int:config_id>', methods=['DELETE'])
def admin_delete_config(config_id):
    """Admin: Delete any config"""
    if 'admin_logged_in' not in session:
        return jsonify({'success': False, 'message': 'Unauthorized'}), 401
    
    with get_db() as conn:
        conn.execute('DELETE FROM configs WHERE id = ?', (config_id,))
        conn.commit()
    
    return jsonify({'success': True, 'message': 'Config deleted'})

@app.route('/api/admin/user/password', methods=['POST'])
def admin_change_user_password():
    """Admin: Change any user's password"""
    if 'admin_logged_in' not in session:
        return jsonify({'success': False, 'message': 'Unauthorized'}), 401
    
    data = request.json
    auth_key = data.get('auth_key', '')
    new_password = data.get('new_password', '')
    
    if not auth_key or not new_password:
        return jsonify({'success': False, 'message': 'Auth key and password required'}), 400
    
    # Hash the new password
    password_hash = hashlib.sha256(new_password.encode()).hexdigest()
    
    with get_db() as conn:
        result = conn.execute(
            'UPDATE users SET password_hash = ? WHERE auth_key = ?',
            (password_hash, auth_key)
        )
        conn.commit()
        
        if result.rowcount == 0:
            return jsonify({'success': False, 'message': 'User not found'}), 404
    
    return jsonify({'success': True, 'message': 'Password changed successfully'})

# ============================================================
# FILE UPLOAD ROUTES
# ============================================================

@app.route('/api/admin/upload/lua', methods=['POST'])
def upload_lua():
    """Upload Lua file"""
    if 'admin_logged_in' not in session:
        return jsonify({'success': False, 'message': 'Unauthorized'}), 401
    
    if 'file' not in request.files:
        return jsonify({'success': False, 'message': 'No file provided'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'success': False, 'message': 'No file selected'}), 400
    
    if file and allowed_file(file.filename, ALLOWED_LUA_EXTENSIONS):
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER_LUA'], filename)
        file.save(filepath)
        
        download_url = f'/luas/{filename}'
        return jsonify({
            'success': True,
            'message': 'Lua file uploaded successfully',
            'filename': filename,
            'url': download_url
        })
    
    return jsonify({'success': False, 'message': 'Invalid file type'}), 400

@app.route('/api/admin/upload/html', methods=['POST'])
def upload_html():
    """Upload HTML file"""
    if 'admin_logged_in' not in session:
        return jsonify({'success': False, 'message': 'Unauthorized'}), 401
    
    if 'file' not in request.files:
        return jsonify({'success': False, 'message': 'No file provided'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'success': False, 'message': 'No file selected'}), 400
    
    if file and allowed_file(file.filename, ALLOWED_HTML_EXTENSIONS):
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER_HTML'], filename)
        file.save(filepath)
        
        view_url = f'/htmls/{filename}'
        return jsonify({
            'success': True,
            'message': 'HTML file uploaded successfully',
            'filename': filename,
            'url': view_url
        })
    
    return jsonify({'success': False, 'message': 'Invalid file type'}), 400

@app.route('/luas/<filename>')
def download_lua(filename):
    """Serve Lua file for download"""
    return send_from_directory(app.config['UPLOAD_FOLDER_LUA'], filename, as_attachment=True)

@app.route('/htmls/<filename>')
def render_html(filename):
    """Render HTML file as webpage"""
    return send_from_directory(app.config['UPLOAD_FOLDER_HTML'], filename)

@app.route('/api/admin/files', methods=['GET'])
def list_uploaded_files():
    """List all uploaded files"""
    if 'admin_logged_in' not in session:
        return jsonify({'success': False, 'message': 'Unauthorized'}), 401
    
    lua_files = os.listdir(app.config['UPLOAD_FOLDER_LUA']) if os.path.exists(app.config['UPLOAD_FOLDER_LUA']) else []
    html_files = os.listdir(app.config['UPLOAD_FOLDER_HTML']) if os.path.exists(app.config['UPLOAD_FOLDER_HTML']) else []
    
    return jsonify({
        'success': True,
        'lua_files': [{'name': f, 'url': f'/luas/{f}'} for f in lua_files],
        'html_files': [{'name': f, 'url': f'/htmls/{f}'} for f in html_files]
    })

if __name__ == '__main__':
    # Create database directory if it doesn't exist
    os.makedirs('instance', exist_ok=True)
    init_db()
    app.run(host='0.0.0.0', port=int(os.getenv('PORT', 5000)), debug=False)
