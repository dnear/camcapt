from flask import Flask, render_template, request, jsonify, session, redirect, url_for
import os
import json
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'camcapt_admin_secret_2024'

RESULTS_DIR = 'results/images'

def load_user_credentials():
    """Load credentials dari file"""
    try:
        with open('users.json', 'r') as f:
            return json.load(f)
    except:
        return {}

def authenticate_user(username, password):
    """Autentikasi user admin"""
    users = load_user_credentials()
    if username in users and users[username]['password'] == password:
        return True
    return False

@app.route('/admin')
def admin_login_page():
    """Halaman login admin"""
    if session.get('admin_logged_in'):
        return redirect(url_for('admin_dashboard'))
    return render_template('admin_login.html')

@app.route('/admin/login', methods=['POST'])
def admin_login():
    """Proses login admin"""
    username = request.form.get('username')
    password = request.form.get('password')
    
    if authenticate_user(username, password):
        session['admin_logged_in'] = True
        session['admin_user'] = username
        return redirect(url_for('admin_dashboard'))
    else:
        return render_template('admin_login.html', error='Username atau password salah')

@app.route('/admin/dashboard')
def admin_dashboard():
    """Halaman dashboard admin"""
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login_page'))
    
    # Hitung statistik
    total_images = len(os.listdir(RESULTS_DIR)) if os.path.exists(RESULTS_DIR) else 0
    
    # Ukuran folder
    total_size = 0
    if os.path.exists(RESULTS_DIR):
        for dirpath, dirnames, filenames in os.walk(RESULTS_DIR):
            for f in filenames:
                fp = os.path.join(dirpath, f)
                total_size += os.path.getsize(fp)
    
    return render_template('admin_dashboard.html', 
                         username=session.get('admin_user'),
                         total_images=total_images,
                         total_size_mb=round(total_size / (1024 * 1024), 2))

@app.route('/admin/logout')
def admin_logout():
    """Logout admin"""
    session.clear()
    return redirect(url_for('admin_login_page'))

@app.route('/admin/api/images')
def admin_api_images():
    """API untuk mendapatkan daftar gambar"""
    if not session.get('admin_logged_in'):
        return jsonify({'error': 'Unauthorized'}), 401
    
    try:
        images = []
        for filename in sorted(os.listdir(RESULTS_DIR), reverse=True):
            if filename.endswith(('.jpg', '.jpeg', '.png')):
                filepath = os.path.join(RESULTS_DIR, filename)
                stat = os.stat(filepath)
                images.append({
                    'name': filename,
                    'size': stat.st_size,
                    'size_mb': round(stat.st_size / (1024 * 1024), 2),
                    'created': datetime.fromtimestamp(stat.st_ctime).strftime('%Y-%m-%d %H:%M:%S'),
                    'client_id': filename.split('_')[2] if '_' in filename else 'unknown'
                })
        return jsonify({'success': True, 'images': images})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

@app.route('/admin/api/delete_image/<filename>', methods=['DELETE'])
def admin_delete_image(filename):
    """API untuk menghapus gambar"""
    if not session.get('admin_logged_in'):
        return jsonify({'error': 'Unauthorized'}), 401
    
    try:
        filepath = os.path.join(RESULTS_DIR, filename)
        if os.path.exists(filepath):
            os.remove(filepath)
            return jsonify({'success': True, 'message': 'Gambar berhasil dihapus'})
        else:
            return jsonify({'success': False, 'message': 'File tidak ditemukan'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

@app.route('/admin/api/stats')
def admin_api_stats():
    """API untuk statistik server"""
    if not session.get('admin_logged_in'):
        return jsonify({'error': 'Unauthorized'}), 401
    
    try:
        # Hitung berbagai statistik
        total_images = len(os.listdir(RESULTS_DIR)) if os.path.exists(RESULTS_DIR) else 0
        
        # Ukuran folder
        total_size = 0
        if os.path.exists(RESULTS_DIR):
            for dirpath, dirnames, filenames in os.walk(RESULTS_DIR):
                for f in filenames:
                    fp = os.path.join(dirpath, f)
                    total_size += os.path.getsize(fp)
        
        # Group by client
        client_stats = {}
        if os.path.exists(RESULTS_DIR):
            for filename in os.listdir(RESULTS_DIR):
                if '_' in filename:
                    client_id = filename.split('_')[2]
                    client_stats[client_id] = client_stats.get(client_id, 0) + 1
        
        return jsonify({
            'success': True,
            'stats': {
                'total_images': total_images,
                'total_size_mb': round(total_size / (1024 * 1024), 2),
                'clients_count': len(client_stats),
                'client_stats': client_stats
            }
        })
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=False)
