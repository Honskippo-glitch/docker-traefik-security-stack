// Update datetime
function updateDateTime() {
    const now = new Date();
    const options = { 
        weekday: 'long', 
        year: 'numeric', 
        month: 'long', 
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit'
    };
    document.getElementById('datetime').textContent = now.toLocaleDateString('en-US', options);
}

updateDateTime();
setInterval(updateDateTime, 1000);

// Console message
console.log('%c🚀 Docker + Traefik + NGINX Running!', 'color: #667eea; font-size: 20px; font-weight: bold;');
console.log('%cHTTPS enabled with self-signed certificate', 'color: #28a745; font-size: 14px;');