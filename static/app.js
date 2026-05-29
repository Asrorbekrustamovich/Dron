// Mavic 3T Web Monitor JavaScript Logic

let map;
let markers = {}; // Store markers mapped by detection ID
let currentActiveId = null;
let lastKnownDetectionsCount = 0;

// Initialize the Application
document.addEventListener("DOMContentLoaded", () => {
    initMap();
    initUIEvents();
    
    // Initial run to format times
    updateRelativeTimes();
    
    // Poll API for new detections every 3 seconds
    setInterval(pollDetections, 3000);
    
    // Periodically update relative time labels (every 10 seconds)
    setInterval(updateRelativeTimes, 10000);
});

// 1. Initialize Leaflet Map with Dark Theme
function initMap() {
    // Default focus: Tashkent, Uzbekistan [41.2995, 69.2401]
    const defaultCenter = [41.2995, 69.2401];
    const defaultZoom = 12;
    
    map = L.map('map', {
        zoomControl: false // Move zoom control to bottom right later
    }).setView(defaultCenter, defaultZoom);
    
    // CartoDB Dark Matter tile layer
    L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> &copy; <a href="https://carto.com/attributions">CARTO</a>',
        subdomains: 'abcd',
        maxZoom: 20
    }).addTo(map);
    
    L.control.zoom({
        position: 'bottomright'
    }).addTo(map);
    
    // Load initial markers from the HTML cards
    loadInitialMarkers();
}

// 2. Load markers from pre-rendered HTML cards (Jinja2)
function loadInitialMarkers() {
    const cards = document.querySelectorAll('.detection-card');
    lastKnownDetectionsCount = cards.length;
    
    cards.forEach(card => {
        const id = card.getAttribute('data-id');
        const lat = parseFloat(card.getAttribute('data-lat'));
        const lon = parseFloat(card.getAttribute('data-lon'));
        const imgUrl = card.querySelector('img').getAttribute('src');
        const timeStr = card.querySelector('.card-time').textContent;
        
        if (!isNaN(lat) && !isNaN(lon)) {
            addMarkerToMap(id, lat, lon, imgUrl, timeStr);
        }
    });
    
    // If we have markers, auto-fit map bounds to show all markers
    fitMapBounds();
}

// 3. Add custom marker with glowing pin to Map
function addMarkerToMap(id, lat, lon, imgUrl, relativeTime) {
    // Custom Div Icon for the glowing pin effect
    const customIcon = L.divIcon({
        className: 'custom-div-icon',
        html: `<div class="marker-pin-glow" id="pin-${id}"></div>`,
        iconSize: [24, 24],
        iconAnchor: [9, 9]
    });
    
    // Construct HTML for Marker Popup
    const popupContent = `
        <div class="popup-content-box">
            <span class="popup-title">ODAM ANIQLANDI</span>
            <img class="popup-image" src="${imgUrl}" alt="Detection Image">
            <div class="popup-telemetry">
                <strong>Lat:</strong> ${lat.toFixed(6)}<br>
                <strong>Lon:</strong> ${lon.toFixed(6)}<br>
                <strong>Vaqt:</strong> ${relativeTime}
            </div>
        </div>
    `;
    
    const marker = L.marker([lat, lon], { icon: customIcon }).addTo(map)
        .bindPopup(popupContent, { offset: L.point(0, -5) });
        
    // Handle click on marker to highlight card in sidebar
    marker.on('click', () => {
        highlightCard(id);
    });
    
    markers[id] = marker;
}

// 4. Focus on a specific detection (pan and zoom)
function focusOnDetection(lat, lon, id) {
    const parsedLat = parseFloat(lat);
    const parsedLon = parseFloat(lon);
    
    if (map && !isNaN(parsedLat) && !isNaN(parsedLon)) {
        map.setView([parsedLat, parsedLon], 18, {
            animate: true,
            duration: 1.0
        });
        
        // Open Leaflet Marker Popup
        if (markers[id]) {
            markers[id].openPopup();
        }
        
        highlightCard(id);
    }
}

// 5. Highlight a card in the sidebar
function highlightCard(id) {
    currentActiveId = id;
    
    // Remove active-card class from all cards
    document.querySelectorAll('.detection-card').forEach(card => {
        card.classList.remove('active-card');
    });
    
    // Add active-card class to selected card
    const selectedCard = document.querySelector(`.detection-card[data-id="${id}"]`);
    if (selectedCard) {
        selectedCard.classList.add('active-card');
        
        // Scroll card into view inside the list container
        selectedCard.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
}

// 6. Fit map bounds to show all markers
function fitMapBounds() {
    const markerKeys = Object.keys(markers);
    if (markerKeys.length === 0) return;
    
    const group = new L.featureGroup(Object.values(markers));
    map.fitBounds(group.getBounds().pad(0.15));
}

// 7. Initialize UI Control Events (like clearing history)
function initUIEvents() {
    const btnClear = document.getElementById('btnClear');
    if (btnClear) {
        btnClear.addEventListener('click', () => {
            if (confirm("Haqiqatan ham barcha aniqlangan odamlar tarixi va rasmlarini tozalab tashlamoqchimisiz?")) {
                clearHistory();
            }
        });
    }
}

// 8. API call to clear history
function clearHistory() {
    fetch('/api/clear', { method: 'POST' })
        .then(res => res.json())
        .then(data => {
            if (data.status === 'success') {
                // Clear map markers
                Object.values(markers).forEach(marker => map.removeLayer(marker));
                markers = {};
                lastKnownDetectionsCount = 0;
                
                // Reset stats UI
                document.getElementById('count-value').textContent = "0";
                document.getElementById('last-seen-value').textContent = "Hech kim";
                
                // Show empty state
                const container = document.getElementById('detections-container');
                container.innerHTML = `
                    <div class="empty-state" id="empty-state">
                        <p>Hozircha hech qanday ma'lumot kelmadi.</p>
                        <span class="pulse-radar">📡</span>
                    </div>
                `;
                
                // Reset map view
                map.setView([41.2995, 69.2401], 12);
            }
        })
        .catch(err => console.error("Error clearing history:", err));
}

// 9. Poll the API for new detection events
function pollDetections() {
    fetch('/api/detections')
        .then(res => res.json())
        .then(data => {
            if (data.length !== lastKnownDetectionsCount) {
                updateDashboardUI(data);
            }
        })
        .catch(err => console.error("Error polling api:", err));
}

// 10. Re-render UI upon receiving new data
function updateDashboardUI(detections) {
    lastKnownDetectionsCount = detections.length;
    
    // Update Stats
    document.getElementById('count-value').textContent = lastKnownDetectionsCount;
    if (lastKnownDetectionsCount > 0) {
        const latest = detections[0];
        document.getElementById('last-seen-value').textContent = 
            `Lat: ${latest.latitude.toFixed(4)}, Lon: ${latest.longitude.toFixed(4)}`;
    } else {
        document.getElementById('last-seen-value').textContent = "Hech kim";
    }
    
    // Redraw Markers on Map
    // Remove old markers
    Object.values(markers).forEach(marker => map.removeLayer(marker));
    markers = {};
    
    // Add new markers
    detections.forEach(d => {
        const relativeTime = getRelativeTime(d.timestamp);
        addMarkerToMap(d.id, d.latitude, d.longitude, d.image_url, relativeTime);
    });
    
    // Update Sidebar List Container
    const container = document.getElementById('detections-container');
    if (detections.length === 0) {
        container.innerHTML = `
            <div class="empty-state" id="empty-state">
                <p>Hozircha hech qanday ma'lumot kelmadi.</p>
                <span class="pulse-radar">📡</span>
            </div>
        `;
        map.setView([41.2995, 69.2401], 12);
    } else {
        let listHtml = '';
        detections.forEach(d => {
            const activeClass = (d.id === currentActiveId) ? 'active-card' : '';
            const relativeTime = getRelativeTime(d.timestamp);
            
            listHtml += `
                <div class="detection-card ${activeClass}" data-id="${d.id}" data-lat="${d.latitude}" data-lon="${d.longitude}" onclick="focusOnDetection('${d.latitude}', '${d.longitude}', '${d.id}')">
                    <div class="card-image-box">
                        <img src="${d.image_url}" alt="Detected human">
                    </div>
                    <div class="card-info">
                        <div class="card-header-info">
                            <span class="card-time" data-timestamp="${d.timestamp}">${relativeTime}</span>
                        </div>
                        <div class="card-telemetry">
                            <p><span>Lat:</span> ${d.latitude.toFixed(6)}</p>
                            <p><span>Lon:</span> ${d.longitude.toFixed(6)}</p>
                            <p><span>Alt:</span> ${d.altitude.toFixed(1)} m</p>
                        </div>
                    </div>
                </div>
            `;
        });
        
        container.innerHTML = listHtml;
    }
    
    // Auto adjust bounds to show markers on first map load or when bounds shift
    if (detections.length > 0) {
        fitMapBounds();
    }
}

// 11. Helper: Calculate Relative Time (relative to current system clock)
function getRelativeTime(timestamp) {
    const now = Date.now();
    const diffMs = now - timestamp;
    
    const diffSec = Math.floor(diffMs / 1000);
    if (diffSec < 5) return "Hozirgina";
    if (diffSec < 60) return `${diffSec} soniya oldin`;
    
    const diffMin = Math.floor(diffSec / 60);
    if (diffMin < 60) return `${diffMin} daqiqa oldin`;
    
    const diffHr = Math.floor(diffMin / 60);
    if (diffHr < 24) return `${diffHr} soat oldin`;
    
    // Fallback to local time format if older than 24h
    const date = new Date(timestamp);
    return date.toLocaleDateString('uz-UZ') + " " + date.toLocaleTimeString('uz-UZ', {hour: '2-digit', minute:'2-digit'});
}

// 12. Helper: Triggers formatting update for all visible relative time labels
function updateRelativeTimes() {
    const timeLabels = document.querySelectorAll('.card-time');
    timeLabels.forEach(label => {
        const timestamp = parseInt(label.getAttribute('data-timestamp'));
        if (!isNaN(timestamp)) {
            label.textContent = getRelativeTime(timestamp);
        }
    });
}
