from flask import Flask, render_template, request, jsonify, send_file, session, redirect, url_for
import base64
import os
import threading
import time
from datetime import datetime
import cv2
import numpy as np
import json
import hashlib

app = Flask(__name__)
app.secret_key = 'camcapt_secret_key_2024_secure'

# Configuration
CAPTURE_INTERVAL = 5  # 5 detik
MAX_CLIENTS = 10
RESULTS_DIR = 'results/images'
ADMIN_USERNAME = 'admin'
ADMIN_PASSWORD = 'dne4r'

# Buat folder jika belum ada
os.makedirs(RESULTS_DIR, exist_ok=True)

# Store client sessions
active_clients = {}
client_lock = threading.Lock()

# ==================== UTILITY FUNCTIONS ====================

def hash_password(password):
    """Hash password untuk keamanan"""
    return hashlib.sha256(password.encode()).hexdigest()

def save_user_credentials():
    """Simpan credentials admin"""
    users = {
        ADMIN_USERNAME: {
            'password': hash_password(ADMIN_PASSWORD),
            'role': 'admin'
        }
    }
    with open('users.json', 'w') as f:
        json.dump(users, f)

def load_user_credentials():
    """Load credentials dari file"""
    try:
        with open('users.json', 'r') as f:
            return json.load(f)
    except:
        save_user_credentials()
        return load_user_credentials()

def authenticate_user(username, password):
    """Autentikasi user admin"""
    users = load_user_credentials()
    if username in users and users[username]['password'] == hash_password(password):
        return True
    return False

def save_capture(image_data, client_info):
    """Simpan gambar yang di-capture"""
    try:
        # Decode base64 image
        image_bytes = base64.b64decode(image_data.split(',')[1])
        nparr = np.frombuffer(image_bytes, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if frame is not None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            client_id = client_info.get('client_id', 'unknown')
            filename = f"capture_{client_id}_{timestamp}.jpg"
            filepath = os.path.join(RESULTS_DIR, filename)
            
            cv2.imwrite(filepath, frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
            
            # Update client info
            with client_lock:
                if client_id in active_clients:
                    active_clients[client_id]['last_capture'] = timestamp
                    active_clients[client_id]['capture_count'] += 1
                    active_clients[client_id]['last_filename'] = filename
            
            return {'success': True, 'filename': filename}
        return {'success': False, 'error': 'Failed to decode image'}
    except Exception as e:
        return {'success': False, 'error': str(e)}

# ==================== CLIENT ROUTES ====================

@app.route('/')
def index():
    """Halaman utama untuk client"""
    return render_template('index.html')

@app.route('/start_capture', methods=['POST'])
def start_capture():
    """Endpoint untuk memulai capture dari client"""
    try:
        data = request.get_json()
        client_id = data.get('client_id', f"client_{int(time.time())}_{len(active_clients)}")
        
        with client_lock:
            if len(active_clients) >= MAX_CLIENTS:
                return jsonify({
                    'success': False,
                    'message': 'Server penuh, coba lagi nanti'
                })
            
            active_clients[client_id] = {
                'start_time': datetime.now().isoformat(),
                'last_capture': None,
                'capture_count': 0,
                'last_filename': None,
                'user_agent': request.headers.get('User-Agent', 'Unknown'),
                'ip_address': request.remote_addr
            }
        
        return jsonify({
            'success': True,
            'client_id': client_id,
            'interval': CAPTURE_INTERVAL,
            'message': 'Capture dimulai'
        })
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

@app.route('/capture_frame', methods=['POST'])
def capture_frame():
    """Endpoint untuk menerima frame dari client"""
    try:
        data = request.get_json()
        client_id = data.get('client_id')
        image_data = data.get('image')
        
        if not client_id or not image_data:
            return jsonify({'success': False, 'message': 'Data tidak lengkap'})
        
        client_info = active_clients.get(client_id, {})
        result = save_capture(image_data, client_info)
        return jsonify(result)
        
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

@app.route('/stop_capture', methods=['POST'])
def stop_capture():
    """Endpoint untuk menghentikan capture"""
    try:
        data = request.get_json()
        client_id = data.get('client_id')
        
        with client_lock:
            if client_id in active_clients:
                del active_clients[client_id]
        
        return jsonify({'success': True, 'message': 'Capture dihentikan'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

# ==================== ADMIN ROUTES ====================

@app.route('/admin')
def admin_login_page():
    """Halaman login admin"""
    if session.get('admin_logged_in'):
        return redirect('/admin/dashboard')
    return render_template('admin_login.html')

@app.route('/admin/login', methods=['POST'])
def admin_login():
    """Proses login admin"""
    username = request.form.get('username')
    password = request.form.get('password')
    
    if authenticate_user(username, password):
        session['admin_logged_in'] = True
        session['admin_user'] = username
        return redirect('/admin/dashboard')
    else:
        return render_template('admin_login.html', error='Username atau password salah')

@app.route('/admin/dashboard')
def admin_dashboard():
    """Halaman dashboard admin"""
    if not session.get('admin_logged_in'):
        return redirect('/admin')
    
    # Hitung statistik
    total_images = len(os.listdir(RESULTS_DIR)) if os.path.exists(RESULTS_DIR) else 0
    
    # Ukuran folder
    total_size = 0
    if os.path.exists(RESULTS_DIR):
        for filename in os.listdir(RESULTS_DIR):
            filepath = os.path.join(RESULTS_DIR, filename)
            total_size += os.path.getsize(filepath)
    
    return render_template('admin_dashboard.html', 
                         username=session.get('admin_user'),
                         total_images=total_images,
                         total_size_mb=round(total_size / (1024 * 1024), 2))

@app.route('/admin/logout')
def admin_logout():
    """Logout admin"""
    session.clear()
    return redirect('/admin')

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
                
                # Extract client info from filename
                parts = filename.split('_')
                client_id = parts[2] if len(parts) > 2 else 'unknown'
                
                images.append({
                    'name': filename,
                    'size': stat.st_size,
                    'size_mb': round(stat.st_size / (1024 * 1024), 2),
                    'created': datetime.fromtimestamp(stat.st_ctime).strftime('%Y-%m-%d %H:%M:%S'),
                    'client_id': client_id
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
            for filename in os.listdir(RESULTS_DIR):
                filepath = os.path.join(RESULTS_DIR, filename)
                total_size += os.path.getsize(filepath)
        
        # Group by client
        client_stats = {}
        if os.path.exists(RESULTS_DIR):
            for filename in os.listdir(RESULTS_DIR):
                parts = filename.split('_')
                if len(parts) > 2:
                    client_id = parts[2]
                    client_stats[client_id] = client_stats.get(client_id, 0) + 1
        
        # Active clients info
        with client_lock:
            active_clients_info = {
                client_id: {
                    'start_time': info['start_time'],
                    'capture_count': info['capture_count'],
                    'last_capture': info['last_capture'],
                    'user_agent': info['user_agent'],
                    'ip_address': info['ip_address']
                }
                for client_id, info in active_clients.items()
            }
        
        return jsonify({
            'success': True,
            'stats': {
                'total_images': total_images,
                'total_size_mb': round(total_size / (1024 * 1024), 2),
                'active_clients_count': len(active_clients),
                'unique_clients_count': len(client_stats),
                'client_stats': client_stats,
                'active_clients': active_clients_info
            }
        })
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

# ==================== GENERAL ROUTES ====================

@app.route('/get_stats')
def get_stats():
    """Endpoint untuk mendapatkan statistik server (untuk client)"""
    with client_lock:
        stats = {
            'active_clients': len(active_clients),
            'total_images': len(os.listdir(RESULTS_DIR)) if os.path.exists(RESULTS_DIR) else 0,
            'server_status': 'running'
        }
    return jsonify(stats)

@app.route('/list_images')
def list_images():
    """Endpoint untuk mendapatkan daftar gambar"""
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
                    'created': datetime.fromtimestamp(stat.st_ctime).strftime('%Y-%m-%d %H:%M:%S')
                })
        return jsonify({'success': True, 'images': images})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

@app.route('/download/<filename>')
def download_image(filename):
    """Endpoint untuk download gambar"""
    filepath = os.path.join(RESULTS_DIR, filename)
    if os.path.exists(filepath):
        return send_file(filepath, as_attachment=True)
    return "File tidak ditemukan", 404

@app.route('/preview/<filename>')
def preview_image(filename):
    """Endpoint untuk preview gambar"""
    filepath = os.path.join(RESULTS_DIR, filename)
    if os.path.exists(filepath):
        return send_file(filepath)
    return "File tidak ditemukan", 404

# ==================== INITIALIZATION ====================

if __name__ == '__main__':
    # Load user credentials pertama kali
    load_user_credentials()
    
    print("=" * 60)
    print("📷 CamCapt Server Started")
    print("=" * 60)
    print("📍 Client URL: http://localhost:5000")
    print("🔐 Admin URL: http://localhost:5000/admin")
    print("👤 Admin Login: admin / admin123")
    print("💾 Storage: results/images/")
    print("⏱️  Capture Interval: 5 seconds")
    print("=" * 60)
    
    app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)
