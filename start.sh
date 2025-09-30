#!/bin/bash

echo "🚀 Starting CamCapt Server..."
echo "================================"

# Check if in correct directory
if [ ! -f "server.py" ]; then
    echo "❌ Error: Please run from camcapt directory"
    exit 1
fi

# Install dependencies if needed
echo "📦 Checking dependencies..."
if ! python -c "import flask" 2>/dev/null; then
    echo "Installing Flask..."
    pip install flask
fi

if ! python -c "import cv2" 2>/dev/null; then
    echo "Installing OpenCV..."
    pkg install opencv-python -y
fi

if ! python -c "import numpy" 2>/dev/null; then
    echo "Installing numpy..."
    pip install numpy
fi

# Create necessary directories
echo "📁 Creating directories..."
mkdir -p results/images
mkdir -p static
mkdir -p templates

# Check if users.json exists
if [ ! -f "users.json" ]; then
    echo "👤 Creating default admin user..."
    python -c "
import hashlib
import json

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

users = {
    'admin': {
        'password': hash_password('admin123'),
        'role': 'admin'
    }
}

with open('users.json', 'w') as f:
    json.dump(users, f)

print('Default credentials: admin / admin123')
"
fi

echo "✅ Setup completed!"
echo ""
echo "🌐 Starting server..."
echo "📍 Client URL: http://localhost:5000"
echo "🔐 Admin URL: http://localhost:5000/admin"
echo "👤 Admin Login: admin / admin123"
echo "⏱️  Capture interval: 5 seconds"
echo ""
echo "Press Ctrl+C to stop server"
echo "================================"

# Start the server
python server.py
