// Admin Dashboard JavaScript
let allImages = [];

// Load data when page loads
document.addEventListener('DOMContentLoaded', function() {
    loadImages();
    loadStats();
    startAutoRefresh();
});

// Load images from server
async function loadImages() {
    showLoading(true);
    
    try {
        const response = await fetch('/admin/api/images');
        const result = await response.json();
        
        if (result.success) {
            allImages = result.images;
            displayImages(allImages);
        } else {
            showError('Failed to load images: ' + result.message);
        }
    } catch (error) {
        showError('Error loading images: ' + error.message);
    } finally {
        showLoading(false);
    }
}

// Display images in grid
function displayImages(images) {
    const container = document.getElementById('imagesContainer');
    
    if (images.length === 0) {
        document.getElementById('emptyMessage').style.display = 'block';
        container.innerHTML = '';
        return;
    }
    
    document.getElementById('emptyMessage').style.display = 'none';
    
    container.innerHTML = images.map(image => `
        <div class="image-card">
            <div class="image-preview">
                <img src="/preview/${image.name}" 
                     alt="${image.name}"
                     onerror="this.src='data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMzAwIiBoZWlnaHQ9IjIwMCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cmVjdCB3aWR0aD0iMTAwJSIgaGVpZ2h0PSIxMDAlIiBmaWxsPSIjZjBmMGYwIi8+PHRleHQgeD0iNTAlIiB5PSI1MCUiIGZvbnQtZmFtaWx5PSJBcmlhbCIgZm9udC1zaXplPSIxNCIgZmlsbD0iIzk5OSIgdGV4dC1hbmNob3I9Im1pZGRsZSIgZHk9Ii4zZW0iPkltYWdlIE5vdCBGb3VuZDwvdGV4dD48L3N2Zz4='">
            </div>
            <div class="image-info">
                <div class="image-name">${image.name}</div>
                <div class="image-meta">
                    <span>${image.size_mb} MB</span>
                    <span>${image.created}</span>
                </div>
                <div class="image-actions">
                    <a href="/preview/${image.name}" target="_blank" class="btn-action btn-view">
                        👁️ View
                    </a>
                    <a href="/download/${image.name}" class="btn-action btn-download">
                        📥 Download
                    </a>
                    <button onclick="deleteImage('${image.name}')" class="btn-action btn-delete">
                        🗑️ Delete
                    </button>
                </div>
            </div>
        </div>
    `).join('');
}

// Load statistics
async function loadStats() {
    try {
        const response = await fetch('/admin/api/stats');
        const result = await response.json();
        
        if (result.success) {
            const stats = result.stats;
            document.getElementById('totalImages').textContent = stats.total_images;
            document.getElementById('totalSize').textContent = stats.total_size_mb + ' MB';
            document.getElementById('activeClients').textContent = stats.clients_count;
            document.getElementById('serverUptime').textContent = 'Online';
            
            // Update server status color
            const uptimeElement = document.getElementById('serverUptime');
            uptimeElement.style.color = '#4CAF50';
        }
    } catch (error) {
        document.getElementById('serverUptime').textContent = 'Offline';
        document.getElementById('serverUptime').style.color = '#dc3545';
    }
}

// Filter images based on search
function filterImages() {
    const searchTerm = document.getElementById('searchBox').value.toLowerCase();
    const filtered = allImages.filter(image => 
        image.name.toLowerCase().includes(searchTerm) ||
        image.created.toLowerCase().includes(searchTerm)
    );
    displayImages(filtered);
}

// Sort images
function sortImages() {
    const sortBy = document.getElementById('sortSelect').value;
    let sorted = [...allImages];
    
    switch(sortBy) {
        case 'newest':
            sorted.sort((a, b) => new Date(b.created) - new Date(a.created));
            break;
        case 'oldest':
            sorted.sort((a, b) => new Date(a.created) - new Date(b.created));
            break;
        case 'size':
            sorted.sort((a, b) => b.size - a.size);
            break;
    }
    
    displayImages(sorted);
}

// Delete image
async function deleteImage(filename) {
    if (!confirm(`Are you sure you want to delete "${filename}"?`)) {
        return;
    }
    
    try {
        const response = await fetch(`/admin/api/delete_image/${filename}`, {
            method: 'DELETE'
        });
        
        const result = await response.json();
        
        if (result.success) {
            showMessage('Image deleted successfully', 'success');
            loadImages();
            loadStats();
        } else {
            showError('Failed to delete image: ' + result.message);
        }
    } catch (error) {
        showError('Error deleting image: ' + error.message);
    }
}

// Refresh data
function refreshData() {
    loadImages();
    loadStats();
    showMessage('Data refreshed', 'info');
}

// Export data (placeholder)
function exportData() {
    showMessage('Export feature coming soon...', 'info');
}

// Clear old images
async function clearOldImages() {
    if (!confirm('Are you sure you want to clear all images? This cannot be undone.')) {
        return;
    }
    
    try {
        // Delete all images
        for (const image of allImages) {
            await fetch(`/admin/api/delete_image/${image.name}`, {
                method: 'DELETE'
            });
        }
        
        showMessage('All images cleared', 'success');
        loadImages();
        loadStats();
    } catch (error) {
        showError('Error clearing images: ' + error.message);
    }
}

// Auto-refresh data every 30 seconds
function startAutoRefresh() {
    setInterval(() => {
        loadStats();
    }, 30000);
}

// Utility functions
function showLoading(show) {
    document.getElementById('loadingMessage').style.display = show ? 'block' : 'none';
}

function showMessage(message, type) {
    // Create temporary message
    const messageDiv = document.createElement('div');
    messageDiv.className = `status-message ${type}`;
    messageDiv.textContent = message;
    messageDiv.style.position = 'fixed';
    messageDiv.style.top = '20px';
    messageDiv.style.right = '20px';
    messageDiv.style.zIndex = '1000';
    messageDiv.style.minWidth = '300px';
    
    document.body.appendChild(messageDiv);
    
    setTimeout(() => {
        document.body.removeChild(messageDiv);
    }, 3000);
}

function showError(message) {
    showMessage(message, 'error');
}

// Keyboard shortcuts
document.addEventListener('keydown', function(e) {
    if (e.ctrlKey || e.metaKey) {
        switch(e.key) {
            case 'r':
                e.preventDefault();
                refreshData();
                break;
            case 'f':
                e.preventDefault();
                document.getElementById('searchBox').focus();
                break;
        }
    }
});
