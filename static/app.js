// Telegram WebApp API
const tg = window.Telegram.WebApp;
tg.ready();
tg.expand();

// State
let currentUser = null;
let selectedService = null;
let selectedDate = null;
let selectedTime = null;
let availableDates = [];

// Cache
const cache = {
    services: null,
    appointments: null,
    reviews: null,
    lastUpdate: {}
};

// Cache duration (5 minutes)
const CACHE_DURATION = 5 * 60 * 1000;

// API Base URL
const API_BASE = window.location.origin;

// Initialize App
document.addEventListener('DOMContentLoaded', async () => {
    await initApp();
    setupEventListeners();
    setupPullToRefresh();
    setupNavigationHistory();
});

// Safe alert function
function showAlert(message) {
    if (tg && typeof tg.showAlert === 'function') {
        try {
            tg.showAlert(message);
        } catch (e) {
            console.warn('showAlert not supported, using fallback');
            alert(message);
        }
    } else {
        alert(message);
    }
}

// Network Status
function setupNetworkStatus() {
    const networkStatus = document.createElement('div');
    networkStatus.className = 'network-status';
    networkStatus.textContent = 'Нет подключения к интернету';
    document.body.appendChild(networkStatus);
    
    function updateNetworkStatus() {
        if (navigator.onLine) {
            networkStatus.classList.remove('offline');
        } else {
            networkStatus.classList.add('offline');
        }
    }
    
    window.addEventListener('online', () => {
        updateNetworkStatus();
        showSuccess('Подключение восстановлено');
        refreshAllData();
    });
    
    window.addEventListener('offline', () => {
        updateNetworkStatus();
        showError('Нет подключения к интернету');
    });
    
    updateNetworkStatus();
}

// Register Service Worker for PWA
if ('serviceWorker' in navigator) {
    window.addEventListener('load', () => {
        navigator.serviceWorker.register('/static/service-worker.js')
            .then((registration) => {
                console.log('ServiceWorker registration successful');
            })
            .catch((err) => {
                console.log('ServiceWorker registration failed: ', err);
            });
    });
}

// Initialize App
async function initApp() {
    try {
        setupNetworkStatus();
        showLoading();
        
        // Get user from Telegram or URL parameters (for testing)
        let telegramId = null;
        
        // Try to get from Telegram WebApp
        try {
            const initData = tg.initDataUnsafe;
            telegramId = initData?.user?.id;
        } catch (e) {
            console.warn('Telegram WebApp not available:', e);
        }
        
        // If not in Telegram, try to get from URL parameters (for testing)
        if (!telegramId) {
            const urlParams = new URLSearchParams(window.location.search);
            telegramId = urlParams.get('telegram_id');
            if (telegramId) {
                telegramId = parseInt(telegramId);
            }
        }
        
        // If still no ID, use test mode with default user
        if (!telegramId) {
            console.warn('No Telegram ID found, using test mode');
            // For testing: use a default test user ID
            // In production, this should redirect or show error
            telegramId = 503144198; // Test user ID from env
        }
        
        // Get user info
        currentUser = await fetchUser(telegramId);
        
        // Update UI
        updateUserInfo();
            await loadServices();
            await loadAppointments();
            await loadPortfolio();
            await loadReviews();
            await loadChat();
            await loadProfile();
            await loadSubscriptions();
            await loadLoyalty();
            
            // Check if user is master
            try {
                const response = await fetch(`${API_BASE}/api/master/check?telegram_id=${currentUser.telegram_id}`);
                if (response.ok) {
                    const data = await response.json();
                    if (data.is_master) {
                        document.getElementById('masterTab').style.display = 'block';
                        await loadMasterStats();
                    }
                }
            } catch (e) {
                console.log('Could not check master status:', e);
            }
        
        hideLoading();
    } catch (error) {
        console.error('Init error:', error);
        showError('Ошибка инициализации приложения: ' + error.message);
        hideLoading();
    }
}

// Export Functions
async function exportAppointmentsData(format) {
    if (!currentUser) return;
    
    const dateFrom = document.getElementById('exportDateFrom').value;
    const dateTo = document.getElementById('exportDateTo').value;
    
    let url = `${API_BASE}/api/master/export/appointments?telegram_id=${currentUser.telegram_id}&format=${format}`;
    if (dateFrom) url += `&date_from=${dateFrom}`;
    if (dateTo) url += `&date_to=${dateTo}`;
    
    try {
        showLoading();
        const response = await fetch(url);
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Ошибка экспорта');
        }
        
        const blob = await response.blob();
        const downloadUrl = window.URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = downloadUrl;
        link.download = response.headers.get('Content-Disposition')?.split('filename=')[1] || `appointments.${format === 'csv' ? 'csv' : 'xlsx'}`;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        window.URL.revokeObjectURL(downloadUrl);
        
        showSuccess('Данные экспортированы!');
    } catch (error) {
        console.error('Error exporting data:', error);
        showError('Ошибка: ' + error.message);
    } finally {
        hideLoading();
    }
}

async function exportClientsData() {
    if (!currentUser) return;
    
    const url = `${API_BASE}/api/master/export/clients?telegram_id=${currentUser.telegram_id}&format=csv`;
    
    try {
        showLoading();
        const response = await fetch(url);
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Ошибка экспорта');
        }
        
        const blob = await response.blob();
        const downloadUrl = window.URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = downloadUrl;
        link.download = response.headers.get('Content-Disposition')?.split('filename=')[1] || 'clients.csv';
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        window.URL.revokeObjectURL(downloadUrl);
        
        showSuccess('Данные экспортированы!');
    } catch (error) {
        console.error('Error exporting clients:', error);
        showError('Ошибка: ' + error.message);
    } finally {
        hideLoading();
    }
}

// Chart rendering
let revenueChartInstance = null;
let appointmentsChartInstance = null;
let servicesChartInstance = null;

function renderCharts(stats) {
    // Destroy existing charts if they exist
    if (revenueChartInstance) revenueChartInstance.destroy();
    if (appointmentsChartInstance) appointmentsChartInstance.destroy();
    if (servicesChartInstance) servicesChartInstance.destroy();
    
    // Revenue Chart
    const revenueCtx = document.getElementById('revenueChart');
    if (revenueCtx && typeof Chart !== 'undefined') {
        revenueChartInstance = new Chart(revenueCtx, {
            type: 'line',
            data: {
                labels: stats.daily_stats.map(d => d.date_label),
                datasets: [{
                    label: 'Доход (₽)',
                    data: stats.daily_stats.map(d => d.revenue),
                    borderColor: 'rgb(255, 107, 157)',
                    backgroundColor: 'rgba(255, 107, 157, 0.1)',
                    tension: 0.4,
                    fill: true
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: true,
                        position: 'top'
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            callback: function(value) {
                                return value + '₽';
                            }
                        }
                    }
                }
            }
        });
    }
    
    // Appointments Chart
    const appointmentsCtx = document.getElementById('appointmentsChart');
    if (appointmentsCtx && typeof Chart !== 'undefined') {
        appointmentsChartInstance = new Chart(appointmentsCtx, {
            type: 'bar',
            data: {
                labels: stats.daily_stats.map(d => d.date_label),
                datasets: [{
                    label: 'Записи',
                    data: stats.daily_stats.map(d => d.appointments),
                    backgroundColor: 'rgba(255, 107, 157, 0.6)',
                    borderColor: 'rgb(255, 107, 157)',
                    borderWidth: 2
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: true,
                        position: 'top'
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            stepSize: 1
                        }
                    }
                }
            }
        });
    }
    
    // Services Chart
    if (stats.popular_services && stats.popular_services.length > 0) {
        const servicesCtx = document.getElementById('servicesChart');
        if (servicesCtx && typeof Chart !== 'undefined') {
            servicesChartInstance = new Chart(servicesCtx, {
                type: 'doughnut',
                data: {
                    labels: stats.popular_services.map(s => s.name),
                    datasets: [{
                        label: 'Записей',
                        data: stats.popular_services.map(s => s.count),
                        backgroundColor: [
                            'rgba(255, 107, 157, 0.8)',
                            'rgba(255, 159, 64, 0.8)',
                            'rgba(75, 192, 192, 0.8)',
                            'rgba(54, 162, 235, 0.8)',
                            'rgba(153, 102, 255, 0.8)'
                        ],
                        borderColor: [
                            'rgb(255, 107, 157)',
                            'rgb(255, 159, 64)',
                            'rgb(75, 192, 192)',
                            'rgb(54, 162, 235)',
                            'rgb(153, 102, 255)'
                        ],
                        borderWidth: 2
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            display: true,
                            position: 'bottom'
                        }
                    }
                }
            });
        }
    }
}

// Error Handling
function showError(message) {
    const errorDiv = document.createElement('div');
    errorDiv.className = 'error-message';
    errorDiv.innerHTML = `⚠️ ${message}`;
    errorDiv.style.position = 'fixed';
    errorDiv.style.top = '20px';
    errorDiv.style.left = '50%';
    errorDiv.style.transform = 'translateX(-50%)';
    errorDiv.style.zIndex = '10000';
    errorDiv.style.maxWidth = '90%';
    errorDiv.style.boxShadow = '0 4px 20px rgba(0, 0, 0, 0.3)';
    
    document.body.appendChild(errorDiv);
    
    setTimeout(() => {
        errorDiv.style.opacity = '0';
        errorDiv.style.transition = 'opacity 0.3s ease';
        setTimeout(() => errorDiv.remove(), 300);
    }, 5000);
}

function showSuccess(message) {
    const successDiv = document.createElement('div');
    successDiv.className = 'success-message';
    successDiv.innerHTML = `✅ ${message}`;
    successDiv.style.position = 'fixed';
    successDiv.style.top = '20px';
    successDiv.style.left = '50%';
    successDiv.style.transform = 'translateX(-50%)';
    successDiv.style.zIndex = '10000';
    successDiv.style.maxWidth = '90%';
    successDiv.style.boxShadow = '0 4px 20px rgba(0, 0, 0, 0.3)';
    
    document.body.appendChild(successDiv);
    
    setTimeout(() => {
        successDiv.style.opacity = '0';
        successDiv.style.transition = 'opacity 0.3s ease';
        setTimeout(() => successDiv.remove(), 300);
    }, 3000);
}

// Enhanced API calls with retry
async function fetchWithRetry(url, options = {}, retries = 3) {
    for (let i = 0; i < retries; i++) {
        try {
            const response = await fetch(url, options);
            if (!response.ok) {
                const error = await response.json().catch(() => ({ detail: 'Unknown error' }));
                throw new Error(error.detail || `HTTP ${response.status}`);
            }
            return response;
        } catch (error) {
            if (i === retries - 1) throw error;
            await new Promise(resolve => setTimeout(resolve, 1000 * (i + 1)));
        }
    }
}

// Validation
function validateAppointmentDate(dateStr, timeStr) {
    const appointmentDate = new Date(`${dateStr}T${timeStr}`);
    const now = new Date();
    
    if (appointmentDate <= now) {
        throw new Error('Нельзя записаться на прошедшее время');
    }
    
    const daysDiff = (appointmentDate - now) / (1000 * 60 * 60 * 24);
    if (daysDiff > 30) {
        throw new Error('Нельзя записаться более чем на 30 дней вперед');
    }
    
    return true;
}

// Setup Event Listeners
function setupEventListeners() {
    // Tab switching
    document.querySelectorAll('.tab').forEach(tab => {
        tab.addEventListener('click', () => {
            const tabName = tab.dataset.tab;
            switchTab(tabName);
        });
    });
    
    // Keyboard shortcuts
    document.addEventListener('keydown', (e) => {
        // ESC to close modals
        if (e.key === 'Escape') {
            const bookingModal = document.getElementById('bookingModal');
            const reviewModal = document.getElementById('reviewModal');
            if (bookingModal?.classList.contains('active')) {
                closeBookingModal();
            }
            if (reviewModal?.classList.contains('active')) {
                closeReviewModal();
            }
        }
    });
}

// Pull to Refresh
let pullToRefreshState = {
    startY: 0,
    currentY: 0,
    isPulling: false,
    threshold: 80
};

function setupPullToRefresh() {
    const container = document.getElementById('appContainer');
    let touchStartY = 0;
    let touchCurrentY = 0;
    let isPulling = false;
    
    container.addEventListener('touchstart', (e) => {
        if (window.scrollY === 0) {
            touchStartY = e.touches[0].clientY;
            isPulling = true;
        }
    });
    
    container.addEventListener('touchmove', (e) => {
        if (!isPulling || window.scrollY > 0) return;
        
        touchCurrentY = e.touches[0].clientY;
        const pullDistance = touchCurrentY - touchStartY;
        
        if (pullDistance > 0) {
            e.preventDefault();
            const pullToRefresh = document.getElementById('pullToRefresh');
            const progress = Math.min(pullDistance / pullToRefreshState.threshold, 1);
            
            pullToRefresh.style.transform = `translateY(${Math.min(pullDistance, pullToRefreshState.threshold)}px)`;
            pullToRefresh.style.opacity = progress;
            
            if (pullDistance >= pullToRefreshState.threshold) {
                pullToRefresh.classList.add('ready');
            } else {
                pullToRefresh.classList.remove('ready');
            }
        }
    });
    
    container.addEventListener('touchend', async () => {
        if (!isPulling) return;
        
        const pullToRefresh = document.getElementById('pullToRefresh');
        const pullDistance = touchCurrentY - touchStartY;
        
        if (pullDistance >= pullToRefreshState.threshold) {
            pullToRefresh.classList.add('refreshing');
            await refreshAllData();
            pullToRefresh.classList.remove('refreshing', 'ready');
        }
        
        pullToRefresh.style.transform = 'translateY(0)';
        pullToRefresh.style.opacity = '0';
        isPulling = false;
        touchStartY = 0;
        touchCurrentY = 0;
    });
}

// Refresh All Data
async function refreshAllData() {
    try {
        showLoading();
        // Invalidate all caches
        cache.services = null;
        cache.appointments = null;
        cache.reviews = null;
        
        // Reload all data
        await Promise.all([
            loadServices(true),
            loadAppointments(true),
            loadReviews(true),
            loadProfile()
        ]);
        
        showSuccess('Данные обновлены');
    } catch (error) {
        console.error('Error refreshing data:', error);
        showError('Ошибка обновления данных');
    } finally {
        hideLoading();
    }
}

// Export Functions
async function exportAppointmentsData(format) {
    if (!currentUser) return;
    
    const dateFrom = document.getElementById('exportDateFrom').value;
    const dateTo = document.getElementById('exportDateTo').value;
    
    let url = `${API_BASE}/api/master/export/appointments?telegram_id=${currentUser.telegram_id}&format=${format}`;
    if (dateFrom) url += `&date_from=${dateFrom}`;
    if (dateTo) url += `&date_to=${dateTo}`;
    
    try {
        showLoading();
        const response = await fetch(url);
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Ошибка экспорта');
        }
        
        const blob = await response.blob();
        const downloadUrl = window.URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = downloadUrl;
        link.download = response.headers.get('Content-Disposition')?.split('filename=')[1] || `appointments.${format === 'csv' ? 'csv' : 'xlsx'}`;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        window.URL.revokeObjectURL(downloadUrl);
        
        showSuccess('Данные экспортированы!');
    } catch (error) {
        console.error('Error exporting data:', error);
        showError('Ошибка: ' + error.message);
    } finally {
        hideLoading();
    }
}

async function exportClientsData() {
    if (!currentUser) return;
    
    const url = `${API_BASE}/api/master/export/clients?telegram_id=${currentUser.telegram_id}&format=csv`;
    
    try {
        showLoading();
        const response = await fetch(url);
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Ошибка экспорта');
        }
        
        const blob = await response.blob();
        const downloadUrl = window.URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = downloadUrl;
        link.download = response.headers.get('Content-Disposition')?.split('filename=')[1] || 'clients.csv';
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        window.URL.revokeObjectURL(downloadUrl);
        
        showSuccess('Данные экспортированы!');
    } catch (error) {
        console.error('Error exporting clients:', error);
        showError('Ошибка: ' + error.message);
    } finally {
        hideLoading();
    }
}

// Chart rendering
let revenueChartInstance = null;
let appointmentsChartInstance = null;
let servicesChartInstance = null;

function renderCharts(stats) {
    // Destroy existing charts if they exist
    if (revenueChartInstance) revenueChartInstance.destroy();
    if (appointmentsChartInstance) appointmentsChartInstance.destroy();
    if (servicesChartInstance) servicesChartInstance.destroy();
    
    // Revenue Chart
    const revenueCtx = document.getElementById('revenueChart');
    if (revenueCtx && typeof Chart !== 'undefined') {
        revenueChartInstance = new Chart(revenueCtx, {
            type: 'line',
            data: {
                labels: stats.daily_stats.map(d => d.date_label),
                datasets: [{
                    label: 'Доход (₽)',
                    data: stats.daily_stats.map(d => d.revenue),
                    borderColor: 'rgb(255, 107, 157)',
                    backgroundColor: 'rgba(255, 107, 157, 0.1)',
                    tension: 0.4,
                    fill: true
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: true,
                        position: 'top'
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            callback: function(value) {
                                return value + '₽';
                            }
                        }
                    }
                }
            }
        });
    }
    
    // Appointments Chart
    const appointmentsCtx = document.getElementById('appointmentsChart');
    if (appointmentsCtx && typeof Chart !== 'undefined') {
        appointmentsChartInstance = new Chart(appointmentsCtx, {
            type: 'bar',
            data: {
                labels: stats.daily_stats.map(d => d.date_label),
                datasets: [{
                    label: 'Записи',
                    data: stats.daily_stats.map(d => d.appointments),
                    backgroundColor: 'rgba(255, 107, 157, 0.6)',
                    borderColor: 'rgb(255, 107, 157)',
                    borderWidth: 2
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: true,
                        position: 'top'
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            stepSize: 1
                        }
                    }
                }
            }
        });
    }
    
    // Services Chart
    if (stats.popular_services && stats.popular_services.length > 0) {
        const servicesCtx = document.getElementById('servicesChart');
        if (servicesCtx && typeof Chart !== 'undefined') {
            servicesChartInstance = new Chart(servicesCtx, {
                type: 'doughnut',
                data: {
                    labels: stats.popular_services.map(s => s.name),
                    datasets: [{
                        label: 'Записей',
                        data: stats.popular_services.map(s => s.count),
                        backgroundColor: [
                            'rgba(255, 107, 157, 0.8)',
                            'rgba(255, 159, 64, 0.8)',
                            'rgba(75, 192, 192, 0.8)',
                            'rgba(54, 162, 235, 0.8)',
                            'rgba(153, 102, 255, 0.8)'
                        ],
                        borderColor: [
                            'rgb(255, 107, 157)',
                            'rgb(255, 159, 64)',
                            'rgb(75, 192, 192)',
                            'rgb(54, 162, 235)',
                            'rgb(153, 102, 255)'
                        ],
                        borderWidth: 2
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            display: true,
                            position: 'bottom'
                        }
                    }
                }
            });
        }
    }
}

// Navigation History
const navigationHistory = [];
let currentHistoryIndex = -1;

function setupNavigationHistory() {
    // Track initial tab
    const initialTab = document.querySelector('.tab.active')?.dataset.tab;
    if (initialTab) {
        navigationHistory.push(initialTab);
        currentHistoryIndex = 0;
    }
    
    // Override switchTab to track history
    const originalSwitchTab = switchTab;
    window.switchTab = function(tabName) {
        // Add to history if different from last
        if (navigationHistory[navigationHistory.length - 1] !== tabName) {
            navigationHistory.push(tabName);
            currentHistoryIndex = navigationHistory.length - 1;
            // Limit history to 10 items
            if (navigationHistory.length > 10) {
                navigationHistory.shift();
                currentHistoryIndex--;
            }
        }
        originalSwitchTab(tabName);
    };
}

// Switch Tab
function switchTab(tabName) {
    // Update tabs
    document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
    document.querySelector(`[data-tab="${tabName}"]`).classList.add('active');
    
    // Update content
    document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
    document.getElementById(`${tabName}-tab`).classList.add('active');
}

// Fetch User
async function fetchUser(telegramId) {
    const response = await fetch(`${API_BASE}/api/user?telegram_id=${telegramId}`);
    if (!response.ok) throw new Error('Failed to fetch user');
    return await response.json();
}

// Update User Info
function updateUserInfo() {
    if (!currentUser) return;
    const userInfoEl = document.getElementById('userInfo');
    if (userInfoEl) {
        userInfoEl.textContent = currentUser.first_name || 'Пользователь';
    }
}

// Load Services with Cache
async function loadServices(forceRefresh = false) {
    try {
        // Check cache
        if (!forceRefresh && cache.services && (Date.now() - cache.lastUpdate.services < CACHE_DURATION)) {
            renderServices(cache.services);
            return;
        }
        
        const response = await fetchWithRetry(`${API_BASE}/api/services`);
        if (!response.ok) throw new Error('Failed to fetch services');
        const services = await response.json();
        
        // Update cache
        cache.services = services;
        cache.lastUpdate.services = Date.now();
        
        renderServices(services);
    } catch (error) {
        console.error('Error loading services:', error);
        // Try to use cached data if available
        if (cache.services) {
            renderServices(cache.services);
            showError('Используются кэшированные данные. Ошибка загрузки: ' + error.message);
        } else {
            document.getElementById('servicesList').innerHTML = '<div class="empty-state"><div class="empty-state-text">Ошибка загрузки услуг</div></div>';
        }
    }
}

// Render Services
function renderServices(services) {
        
    const servicesList = document.getElementById('servicesList');
    if (services.length === 0) {
        servicesList.innerHTML = '<div class="empty-state"><div class="empty-state-icon">💅</div><div class="empty-state-text">Услуги временно недоступны</div></div>';
        return;
    }
    
    // Store services for search
    allServices = services;
    
    servicesList.innerHTML = services.map(service => `
        <div class="service-card" onclick="openBookingModal(${service.id}, '${service.name}', ${service.price})">
            <div class="service-header">
                <div class="service-name">${service.name}</div>
                <div class="service-price">${service.price}₽</div>
            </div>
            <div class="service-description">${service.description || ''}</div>
            <div class="service-meta">
                <span>⏱️ ${service.duration_minutes} мин</span>
            </div>
        </div>
    `).join('');
}

// Load Appointments with Cache
async function loadAppointments(forceRefresh = false) {
    if (!currentUser) return;
    
    try {
        // Check cache
        if (!forceRefresh && cache.appointments && (Date.now() - cache.lastUpdate.appointments < CACHE_DURATION)) {
            renderAppointments(cache.appointments);
            return;
        }
        
        const response = await fetchWithRetry(`${API_BASE}/api/appointments?telegram_id=${currentUser.telegram_id}`);
        if (!response.ok) throw new Error('Failed to fetch appointments');
        const appointments = await response.json();
        
        // Update cache
        cache.appointments = appointments;
        cache.lastUpdate.appointments = Date.now();
        
        renderAppointments(appointments);
    } catch (error) {
        console.error('Error loading appointments:', error);
        // Try to use cached data if available
        if (cache.appointments) {
            renderAppointments(cache.appointments);
            showError('Используются кэшированные данные. Ошибка загрузки: ' + error.message);
        } else {
            document.getElementById('appointmentsList').innerHTML = '<div class="empty-state"><div class="empty-state-text">Ошибка загрузки записей</div></div>';
        }
    }
}

// Render Appointments
function renderAppointments(appointments) {
    const appointmentsList = document.getElementById('appointmentsList');
    if (appointments.length === 0) {
        appointmentsList.innerHTML = '<div class="empty-state"><div class="empty-state-icon">📅</div><div class="empty-state-text">У вас пока нет записей</div></div>';
        return;
    }
    
    // Store appointments globally for filtering and calendar
    window.allAppointments = appointments;
    
    // Update calendar if it's active
    if (currentView === 'calendar') {
        renderCalendar();
    }
    
    appointmentsList.innerHTML = appointments.map(apt => {
            const date = new Date(apt.appointment_date);
            const statusLabels = {
                'pending': 'Ожидает',
                'confirmed': 'Подтверждена',
                'completed': 'Завершена',
                'cancelled': 'Отменена'
            };
            
            const canCancel = apt.status === 'pending' || apt.status === 'confirmed';
            const canReview = apt.status === 'completed' && !apt.has_review;
            
            return `
                <div class="appointment-card" data-status="${apt.status}">
                    <div class="appointment-header">
                        <div class="appointment-date">${formatDateTime(date)}</div>
                        <div class="appointment-status ${apt.status}">${statusLabels[apt.status] || apt.status}</div>
                    </div>
                    <div class="appointment-service">${apt.service_name}</div>
                    <div class="appointment-price">${apt.final_price}₽</div>
                    ${apt.master_notes ? `<div style="margin-top: 12px; padding-top: 12px; border-top: 1px solid var(--border-color); color: var(--text-secondary); font-size: 14px;">${apt.master_notes}</div>` : ''}
                    <div class="appointment-actions">
                        ${canCancel ? `<button class="btn btn-danger btn-sm" onclick="cancelAppointment(${apt.id})">Отменить</button>` : ''}
                        ${canReview ? `<button class="btn btn-primary btn-sm" onclick="openReviewModal(${apt.id})">Оставить отзыв</button>` : ''}
                    </div>
                </div>
            `;
        }).join('');
}

// Load Reviews with Cache
async function loadReviews(forceRefresh = false) {
    try {
        // Check cache
        if (!forceRefresh && cache.reviews && (Date.now() - cache.lastUpdate.reviews < CACHE_DURATION)) {
            renderReviews(cache.reviews);
            return;
        }
        
        const response = await fetchWithRetry(`${API_BASE}/api/reviews`);
        if (!response.ok) throw new Error('Failed to fetch reviews');
        const reviews = await response.json();
        
        // Update cache
        cache.reviews = reviews;
        cache.lastUpdate.reviews = Date.now();
        
        renderReviews(reviews);
    } catch (error) {
        console.error('Error loading reviews:', error);
        // Try to use cached data if available
        if (cache.reviews) {
            renderReviews(cache.reviews);
            showError('Используются кэшированные данные. Ошибка загрузки: ' + error.message);
        } else {
            document.getElementById('reviewsList').innerHTML = '<div class="empty-state"><div class="empty-state-text">Ошибка загрузки отзывов</div></div>';
        }
    }
}

// Render Reviews
function renderReviews(reviews) {
    const reviewsList = document.getElementById('reviewsList');
        if (reviews.length === 0) {
            reviewsList.innerHTML = '<div class="empty-state"><div class="empty-state-icon">⭐</div><div class="empty-state-text">Пока нет отзывов</div></div>';
            return;
        }
        
        reviewsList.innerHTML = reviews.map(review => {
            const date = review.created_at ? new Date(review.created_at) : null;
            return `
                <div class="review-card">
                    <div class="review-header">
                        <div class="review-author">${review.user_name}</div>
                        <div class="review-rating">${'⭐'.repeat(review.rating)}</div>
                    </div>
                    ${review.text ? `<div class="review-text">${review.text}</div>` : ''}
                    ${date ? `<div class="review-date">${formatDate(date)}</div>` : ''}
                </div>
            `;
        }).join('');
}

// Load Profile
async function loadProfile() {
    if (!currentUser) return;
    
    try {
        // Get user statistics
        const appointments = window.allAppointments || [];
        const totalAppointments = appointments.length;
        const completedAppointments = appointments.filter(a => a.status === 'completed').length;
        const pendingAppointments = appointments.filter(a => a.status === 'pending' || a.status === 'confirmed').length;
        
        const profileContent = document.getElementById('profileContent');
        profileContent.innerHTML = `
            <div class="profile-card">
                <div class="profile-item">
                    <div class="profile-label">Имя</div>
                    <div class="profile-value">${currentUser.first_name || 'Не указано'}</div>
                </div>
                <div class="profile-item">
                    <div class="profile-label">Реферальный код</div>
                    <div class="profile-value">
                        <div class="referral-code" onclick="copyReferralCode('${currentUser.referral_code}')" style="cursor: pointer;">${currentUser.referral_code}</div>
                    </div>
                </div>
                <div class="profile-item">
                    <div class="profile-label">Реферальные баллы</div>
                    <div class="profile-value">${currentUser.referral_points || 0}</div>
                </div>
            </div>
            <div class="stats-card">
                <h3>Статистика</h3>
                <div class="stats-grid">
                    <div class="stat-item">
                        <div class="stat-value">${totalAppointments}</div>
                        <div class="stat-label">Всего записей</div>
                    </div>
                    <div class="stat-item">
                        <div class="stat-value">${completedAppointments}</div>
                        <div class="stat-label">Завершено</div>
                    </div>
                    <div class="stat-item">
                        <div class="stat-value">${pendingAppointments}</div>
                        <div class="stat-label">Предстоящих</div>
                    </div>
                </div>
            </div>
        `;
    } catch (error) {
        console.error('Error loading profile:', error);
    }
}

// Copy Referral Code
function copyReferralCode(code) {
    if (navigator.clipboard) {
        navigator.clipboard.writeText(code).then(() => {
            showSuccess('Реферальный код скопирован!');
        });
    } else {
        showSuccess(`Реферальный код: ${code}`);
    }
}

// Open Booking Modal
async function openBookingModal(serviceId, serviceName, servicePrice) {
    selectedService = { id: serviceId, name: serviceName, price: servicePrice };
    selectedDate = null;
    selectedTime = null;
    
    document.getElementById('modalServiceName').textContent = serviceName;
    document.getElementById('dateSelection').style.display = 'block';
    document.getElementById('timeSelection').style.display = 'none';
    document.getElementById('confirmBookingBtn').disabled = true;
    
    // Load available dates
    showLoading();
    try {
        const response = await fetch(`${API_BASE}/api/available-dates?service_id=${serviceId}`);
        if (!response.ok) throw new Error('Failed to fetch available dates');
        availableDates = await response.json();
        
        const datesGrid = document.getElementById('datesGrid');
        if (availableDates.length === 0) {
            datesGrid.innerHTML = '<div class="empty-state"><div class="empty-state-text">Нет доступных дат</div></div>';
            showAlert('Нет доступных дат для записи');
        } else {
            datesGrid.innerHTML = availableDates.map(date => `
                <button class="date-btn" onclick="selectDate('${date.date}', '${date.date_display}', '${date.day_name}')">
                    <div>${date.day_name}</div>
                    <div style="font-weight: 600;">${date.date_display}</div>
                </button>
            `).join('');
        }
    } catch (error) {
        console.error('Error loading dates:', error);
        showAlert('Ошибка загрузки доступных дат');
    }
    hideLoading();
    
    document.getElementById('bookingModal').classList.add('active');
}

// Select Date
function selectDate(date, dateDisplay, dayName) {
    selectedDate = date;
    
    // Update UI
    document.querySelectorAll('.date-btn').forEach(btn => btn.classList.remove('selected'));
    event.target.closest('.date-btn').classList.add('selected');
    
    // Show times
    const dateData = availableDates.find(d => d.date === date);
    if (dateData && dateData.times.length > 0) {
        const timesGrid = document.getElementById('timesGrid');
        timesGrid.innerHTML = dateData.times.map(time => `
            <button class="time-btn" onclick="selectTime('${time}')">${time}</button>
        `).join('');
        
        document.getElementById('timeSelection').style.display = 'block';
    } else {
        showAlert('Нет доступного времени на эту дату');
    }
}

// Select Time
function selectTime(time) {
    selectedTime = time;
    
    // Update UI
    document.querySelectorAll('.time-btn').forEach(btn => btn.classList.remove('selected'));
    event.target.classList.add('selected');
    
    // Enable confirm button
    document.getElementById('confirmBookingBtn').disabled = false;
}

// Confirm Booking
async function confirmBooking() {
    if (!selectedService || !selectedDate || !selectedTime) {
        showError('Пожалуйста, выберите дату и время');
        return;
    }
    
    if (!currentUser) {
        showError('Ошибка: пользователь не найден');
        return;
    }
    
    try {
        // Validate date
        validateAppointmentDate(selectedDate, selectedTime);
    } catch (error) {
        showError(error.message);
        return;
    }
    
    showLoading();
    
    try {
        const appointmentDateTime = `${selectedDate}T${selectedTime}:00`;
        const response = await fetchWithRetry(`${API_BASE}/api/appointments`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                telegram_id: currentUser.telegram_id,
                service_id: selectedService.id,
                appointment_date: appointmentDateTime
            })
        });
        
        const result = await response.json();
        showSuccess(result.message || 'Запись успешно создана!');
        closeBookingModal();
        await loadAppointments();
        await loadProfile();
        if (currentView === 'calendar') {
            renderCalendar();
        }
    } catch (error) {
        console.error('Error creating appointment:', error);
        showError('Ошибка: ' + error.message);
    } finally {
        hideLoading();
    }
}

// Export Functions
async function exportAppointmentsData(format) {
    if (!currentUser) return;
    
    const dateFrom = document.getElementById('exportDateFrom').value;
    const dateTo = document.getElementById('exportDateTo').value;
    
    let url = `${API_BASE}/api/master/export/appointments?telegram_id=${currentUser.telegram_id}&format=${format}`;
    if (dateFrom) url += `&date_from=${dateFrom}`;
    if (dateTo) url += `&date_to=${dateTo}`;
    
    try {
        showLoading();
        const response = await fetch(url);
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Ошибка экспорта');
        }
        
        const blob = await response.blob();
        const downloadUrl = window.URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = downloadUrl;
        link.download = response.headers.get('Content-Disposition')?.split('filename=')[1] || `appointments.${format === 'csv' ? 'csv' : 'xlsx'}`;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        window.URL.revokeObjectURL(downloadUrl);
        
        showSuccess('Данные экспортированы!');
    } catch (error) {
        console.error('Error exporting data:', error);
        showError('Ошибка: ' + error.message);
    } finally {
        hideLoading();
    }
}

async function exportClientsData() {
    if (!currentUser) return;
    
    const url = `${API_BASE}/api/master/export/clients?telegram_id=${currentUser.telegram_id}&format=csv`;
    
    try {
        showLoading();
        const response = await fetch(url);
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Ошибка экспорта');
        }
        
        const blob = await response.blob();
        const downloadUrl = window.URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = downloadUrl;
        link.download = response.headers.get('Content-Disposition')?.split('filename=')[1] || 'clients.csv';
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        window.URL.revokeObjectURL(downloadUrl);
        
        showSuccess('Данные экспортированы!');
    } catch (error) {
        console.error('Error exporting clients:', error);
        showError('Ошибка: ' + error.message);
    } finally {
        hideLoading();
    }
}

// Chart rendering
let revenueChartInstance = null;
let appointmentsChartInstance = null;
let servicesChartInstance = null;

function renderCharts(stats) {
    // Destroy existing charts if they exist
    if (revenueChartInstance) revenueChartInstance.destroy();
    if (appointmentsChartInstance) appointmentsChartInstance.destroy();
    if (servicesChartInstance) servicesChartInstance.destroy();
    
    // Revenue Chart
    const revenueCtx = document.getElementById('revenueChart');
    if (revenueCtx && typeof Chart !== 'undefined') {
        revenueChartInstance = new Chart(revenueCtx, {
            type: 'line',
            data: {
                labels: stats.daily_stats.map(d => d.date_label),
                datasets: [{
                    label: 'Доход (₽)',
                    data: stats.daily_stats.map(d => d.revenue),
                    borderColor: 'rgb(255, 107, 157)',
                    backgroundColor: 'rgba(255, 107, 157, 0.1)',
                    tension: 0.4,
                    fill: true
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: true,
                        position: 'top'
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            callback: function(value) {
                                return value + '₽';
                            }
                        }
                    }
                }
            }
        });
    }
    
    // Appointments Chart
    const appointmentsCtx = document.getElementById('appointmentsChart');
    if (appointmentsCtx && typeof Chart !== 'undefined') {
        appointmentsChartInstance = new Chart(appointmentsCtx, {
            type: 'bar',
            data: {
                labels: stats.daily_stats.map(d => d.date_label),
                datasets: [{
                    label: 'Записи',
                    data: stats.daily_stats.map(d => d.appointments),
                    backgroundColor: 'rgba(255, 107, 157, 0.6)',
                    borderColor: 'rgb(255, 107, 157)',
                    borderWidth: 2
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: true,
                        position: 'top'
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            stepSize: 1
                        }
                    }
                }
            }
        });
    }
    
    // Services Chart
    if (stats.popular_services && stats.popular_services.length > 0) {
        const servicesCtx = document.getElementById('servicesChart');
        if (servicesCtx && typeof Chart !== 'undefined') {
            servicesChartInstance = new Chart(servicesCtx, {
                type: 'doughnut',
                data: {
                    labels: stats.popular_services.map(s => s.name),
                    datasets: [{
                        label: 'Записей',
                        data: stats.popular_services.map(s => s.count),
                        backgroundColor: [
                            'rgba(255, 107, 157, 0.8)',
                            'rgba(255, 159, 64, 0.8)',
                            'rgba(75, 192, 192, 0.8)',
                            'rgba(54, 162, 235, 0.8)',
                            'rgba(153, 102, 255, 0.8)'
                        ],
                        borderColor: [
                            'rgb(255, 107, 157)',
                            'rgb(255, 159, 64)',
                            'rgb(75, 192, 192)',
                            'rgb(54, 162, 235)',
                            'rgb(153, 102, 255)'
                        ],
                        borderWidth: 2
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            display: true,
                            position: 'bottom'
                        }
                    }
                }
            });
        }
    }
}

// Close Booking Modal
function closeBookingModal() {
    document.getElementById('bookingModal').classList.remove('active');
    selectedService = null;
    selectedDate = null;
    selectedTime = null;
}

// Format Date
function formatDate(date) {
    return date.toLocaleDateString('ru-RU', {
        day: 'numeric',
        month: 'long',
        year: 'numeric'
    });
}

// Format DateTime
function formatDateTime(date) {
    return date.toLocaleString('ru-RU', {
        day: 'numeric',
        month: 'long',
        year: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    });
}

// Show Loading
function showLoading() {
    document.getElementById('loadingOverlay').classList.add('active');
}

// Hide Loading
function hideLoading() {
    document.getElementById('loadingOverlay').classList.remove('active');
}

// State for reviews
let selectedRating = 0;
let reviewAppointmentId = null;

// Cancel Appointment
async function cancelAppointment(appointmentId) {
    if (!confirm('Вы уверены, что хотите отменить запись?')) {
        return;
    }
    
    try {
        showLoading();
        const response = await fetchWithRetry(
            `${API_BASE}/api/appointments/${appointmentId}?telegram_id=${currentUser.telegram_id}`,
            { method: 'DELETE' }
        );
        
        const result = await response.json();
        showSuccess('Запись успешно отменена');
        // Invalidate cache and reload
        cache.appointments = null;
        await loadAppointments(true);
        if (currentView === 'calendar') {
            renderCalendar();
        }
    } catch (error) {
        console.error('Error cancelling appointment:', error);
        showError('Ошибка: ' + error.message);
    } finally {
        hideLoading();
    }
}

// Export Functions
async function exportAppointmentsData(format) {
    if (!currentUser) return;
    
    const dateFrom = document.getElementById('exportDateFrom').value;
    const dateTo = document.getElementById('exportDateTo').value;
    
    let url = `${API_BASE}/api/master/export/appointments?telegram_id=${currentUser.telegram_id}&format=${format}`;
    if (dateFrom) url += `&date_from=${dateFrom}`;
    if (dateTo) url += `&date_to=${dateTo}`;
    
    try {
        showLoading();
        const response = await fetch(url);
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Ошибка экспорта');
        }
        
        const blob = await response.blob();
        const downloadUrl = window.URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = downloadUrl;
        link.download = response.headers.get('Content-Disposition')?.split('filename=')[1] || `appointments.${format === 'csv' ? 'csv' : 'xlsx'}`;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        window.URL.revokeObjectURL(downloadUrl);
        
        showSuccess('Данные экспортированы!');
    } catch (error) {
        console.error('Error exporting data:', error);
        showError('Ошибка: ' + error.message);
    } finally {
        hideLoading();
    }
}

async function exportClientsData() {
    if (!currentUser) return;
    
    const url = `${API_BASE}/api/master/export/clients?telegram_id=${currentUser.telegram_id}&format=csv`;
    
    try {
        showLoading();
        const response = await fetch(url);
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Ошибка экспорта');
        }
        
        const blob = await response.blob();
        const downloadUrl = window.URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = downloadUrl;
        link.download = response.headers.get('Content-Disposition')?.split('filename=')[1] || 'clients.csv';
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        window.URL.revokeObjectURL(downloadUrl);
        
        showSuccess('Данные экспортированы!');
    } catch (error) {
        console.error('Error exporting clients:', error);
        showError('Ошибка: ' + error.message);
    } finally {
        hideLoading();
    }
}

// Chart rendering
let revenueChartInstance = null;
let appointmentsChartInstance = null;
let servicesChartInstance = null;

function renderCharts(stats) {
    // Destroy existing charts if they exist
    if (revenueChartInstance) revenueChartInstance.destroy();
    if (appointmentsChartInstance) appointmentsChartInstance.destroy();
    if (servicesChartInstance) servicesChartInstance.destroy();
    
    // Revenue Chart
    const revenueCtx = document.getElementById('revenueChart');
    if (revenueCtx && typeof Chart !== 'undefined') {
        revenueChartInstance = new Chart(revenueCtx, {
            type: 'line',
            data: {
                labels: stats.daily_stats.map(d => d.date_label),
                datasets: [{
                    label: 'Доход (₽)',
                    data: stats.daily_stats.map(d => d.revenue),
                    borderColor: 'rgb(255, 107, 157)',
                    backgroundColor: 'rgba(255, 107, 157, 0.1)',
                    tension: 0.4,
                    fill: true
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: true,
                        position: 'top'
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            callback: function(value) {
                                return value + '₽';
                            }
                        }
                    }
                }
            }
        });
    }
    
    // Appointments Chart
    const appointmentsCtx = document.getElementById('appointmentsChart');
    if (appointmentsCtx && typeof Chart !== 'undefined') {
        appointmentsChartInstance = new Chart(appointmentsCtx, {
            type: 'bar',
            data: {
                labels: stats.daily_stats.map(d => d.date_label),
                datasets: [{
                    label: 'Записи',
                    data: stats.daily_stats.map(d => d.appointments),
                    backgroundColor: 'rgba(255, 107, 157, 0.6)',
                    borderColor: 'rgb(255, 107, 157)',
                    borderWidth: 2
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: true,
                        position: 'top'
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            stepSize: 1
                        }
                    }
                }
            }
        });
    }
    
    // Services Chart
    if (stats.popular_services && stats.popular_services.length > 0) {
        const servicesCtx = document.getElementById('servicesChart');
        if (servicesCtx && typeof Chart !== 'undefined') {
            servicesChartInstance = new Chart(servicesCtx, {
                type: 'doughnut',
                data: {
                    labels: stats.popular_services.map(s => s.name),
                    datasets: [{
                        label: 'Записей',
                        data: stats.popular_services.map(s => s.count),
                        backgroundColor: [
                            'rgba(255, 107, 157, 0.8)',
                            'rgba(255, 159, 64, 0.8)',
                            'rgba(75, 192, 192, 0.8)',
                            'rgba(54, 162, 235, 0.8)',
                            'rgba(153, 102, 255, 0.8)'
                        ],
                        borderColor: [
                            'rgb(255, 107, 157)',
                            'rgb(255, 159, 64)',
                            'rgb(75, 192, 192)',
                            'rgb(54, 162, 235)',
                            'rgb(153, 102, 255)'
                        ],
                        borderWidth: 2
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            display: true,
                            position: 'bottom'
                        }
                    }
                }
            });
        }
    }
}

// Open Review Modal
function openReviewModal(appointmentId = null) {
    reviewAppointmentId = appointmentId;
    selectedRating = 0;
    document.getElementById('reviewText').value = '';
    updateStars(0);
    document.getElementById('reviewModal').classList.add('active');
}

// Close Review Modal
function closeReviewModal() {
    document.getElementById('reviewModal').classList.remove('active');
    selectedRating = 0;
    reviewAppointmentId = null;
}

// Star Rating
document.addEventListener('DOMContentLoaded', () => {
    const stars = document.querySelectorAll('.star');
    stars.forEach(star => {
        star.addEventListener('click', () => {
            const rating = parseInt(star.dataset.rating);
            selectedRating = rating;
            updateStars(rating);
            document.getElementById('submitReviewBtn').disabled = false;
        });
        
        star.addEventListener('mouseenter', () => {
            const rating = parseInt(star.dataset.rating);
            updateStars(rating);
        });
    });
    
    const starsContainer = document.getElementById('starsContainer');
    if (starsContainer) {
        starsContainer.addEventListener('mouseleave', () => {
            updateStars(selectedRating);
        });
    }
});

function updateStars(rating) {
    const stars = document.querySelectorAll('.star');
    const ratingTexts = {
        0: 'Выберите оценку',
        1: 'Ужасно',
        2: 'Плохо',
        3: 'Нормально',
        4: 'Хорошо',
        5: 'Отлично'
    };
    
    stars.forEach((star, index) => {
        if (index < rating) {
            star.style.opacity = '1';
            star.style.transform = 'scale(1.2)';
        } else {
            star.style.opacity = '0.3';
            star.style.transform = 'scale(1)';
        }
    });
    
    document.getElementById('ratingText').textContent = ratingTexts[rating] || '';
}

// Submit Review
async function submitReview() {
    if (selectedRating === 0) {
        showError('Пожалуйста, выберите оценку');
        return;
    }
    
    const reviewText = document.getElementById('reviewText').value.trim();
    if (reviewText && reviewText.length < 10) {
        showError('Текст отзыва должен содержать минимум 10 символов');
        return;
    }
    
    if (reviewText && reviewText.length > 1000) {
        showError('Текст отзыва не должен превышать 1000 символов');
        return;
    }
    
    try {
        showLoading();
        const response = await fetchWithRetry(`${API_BASE}/api/reviews`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                telegram_id: currentUser.telegram_id,
                appointment_id: reviewAppointmentId,
                rating: selectedRating,
                text: reviewText || null
            })
        });
        
        const result = await response.json();
        showSuccess(result.message || 'Отзыв успешно создан! Вы получили скидку.');
        closeReviewModal();
        // Invalidate caches and reload
        cache.reviews = null;
        cache.appointments = null;
        await loadReviews(true);
        await loadAppointments(true);
        await loadProfile(); // Update stats
    } catch (error) {
        console.error('Error submitting review:', error);
        showError('Ошибка: ' + error.message);
    } finally {
        hideLoading();
    }
}

// Export Functions
async function exportAppointmentsData(format) {
    if (!currentUser) return;
    
    const dateFrom = document.getElementById('exportDateFrom').value;
    const dateTo = document.getElementById('exportDateTo').value;
    
    let url = `${API_BASE}/api/master/export/appointments?telegram_id=${currentUser.telegram_id}&format=${format}`;
    if (dateFrom) url += `&date_from=${dateFrom}`;
    if (dateTo) url += `&date_to=${dateTo}`;
    
    try {
        showLoading();
        const response = await fetch(url);
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Ошибка экспорта');
        }
        
        const blob = await response.blob();
        const downloadUrl = window.URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = downloadUrl;
        link.download = response.headers.get('Content-Disposition')?.split('filename=')[1] || `appointments.${format === 'csv' ? 'csv' : 'xlsx'}`;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        window.URL.revokeObjectURL(downloadUrl);
        
        showSuccess('Данные экспортированы!');
    } catch (error) {
        console.error('Error exporting data:', error);
        showError('Ошибка: ' + error.message);
    } finally {
        hideLoading();
    }
}

async function exportClientsData() {
    if (!currentUser) return;
    
    const url = `${API_BASE}/api/master/export/clients?telegram_id=${currentUser.telegram_id}&format=csv`;
    
    try {
        showLoading();
        const response = await fetch(url);
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Ошибка экспорта');
        }
        
        const blob = await response.blob();
        const downloadUrl = window.URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = downloadUrl;
        link.download = response.headers.get('Content-Disposition')?.split('filename=')[1] || 'clients.csv';
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        window.URL.revokeObjectURL(downloadUrl);
        
        showSuccess('Данные экспортированы!');
    } catch (error) {
        console.error('Error exporting clients:', error);
        showError('Ошибка: ' + error.message);
    } finally {
        hideLoading();
    }
}

// Chart rendering
let revenueChartInstance = null;
let appointmentsChartInstance = null;
let servicesChartInstance = null;

function renderCharts(stats) {
    // Destroy existing charts if they exist
    if (revenueChartInstance) revenueChartInstance.destroy();
    if (appointmentsChartInstance) appointmentsChartInstance.destroy();
    if (servicesChartInstance) servicesChartInstance.destroy();
    
    // Revenue Chart
    const revenueCtx = document.getElementById('revenueChart');
    if (revenueCtx && typeof Chart !== 'undefined') {
        revenueChartInstance = new Chart(revenueCtx, {
            type: 'line',
            data: {
                labels: stats.daily_stats.map(d => d.date_label),
                datasets: [{
                    label: 'Доход (₽)',
                    data: stats.daily_stats.map(d => d.revenue),
                    borderColor: 'rgb(255, 107, 157)',
                    backgroundColor: 'rgba(255, 107, 157, 0.1)',
                    tension: 0.4,
                    fill: true
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: true,
                        position: 'top'
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            callback: function(value) {
                                return value + '₽';
                            }
                        }
                    }
                }
            }
        });
    }
    
    // Appointments Chart
    const appointmentsCtx = document.getElementById('appointmentsChart');
    if (appointmentsCtx && typeof Chart !== 'undefined') {
        appointmentsChartInstance = new Chart(appointmentsCtx, {
            type: 'bar',
            data: {
                labels: stats.daily_stats.map(d => d.date_label),
                datasets: [{
                    label: 'Записи',
                    data: stats.daily_stats.map(d => d.appointments),
                    backgroundColor: 'rgba(255, 107, 157, 0.6)',
                    borderColor: 'rgb(255, 107, 157)',
                    borderWidth: 2
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: true,
                        position: 'top'
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            stepSize: 1
                        }
                    }
                }
            }
        });
    }
    
    // Services Chart
    if (stats.popular_services && stats.popular_services.length > 0) {
        const servicesCtx = document.getElementById('servicesChart');
        if (servicesCtx && typeof Chart !== 'undefined') {
            servicesChartInstance = new Chart(servicesCtx, {
                type: 'doughnut',
                data: {
                    labels: stats.popular_services.map(s => s.name),
                    datasets: [{
                        label: 'Записей',
                        data: stats.popular_services.map(s => s.count),
                        backgroundColor: [
                            'rgba(255, 107, 157, 0.8)',
                            'rgba(255, 159, 64, 0.8)',
                            'rgba(75, 192, 192, 0.8)',
                            'rgba(54, 162, 235, 0.8)',
                            'rgba(153, 102, 255, 0.8)'
                        ],
                        borderColor: [
                            'rgb(255, 107, 157)',
                            'rgb(255, 159, 64)',
                            'rgb(75, 192, 192)',
                            'rgb(54, 162, 235)',
                            'rgb(153, 102, 255)'
                        ],
                        borderWidth: 2
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            display: true,
                            position: 'bottom'
                        }
                    }
                }
            });
        }
    }
}

// Search functionality
let allServices = [];

async function toggleSearch() {
    const searchBar = document.getElementById('searchBar');
    if (searchBar.style.display === 'none') {
        searchBar.style.display = 'flex';
        document.getElementById('searchInput').focus();
    } else {
        searchBar.style.display = 'none';
        document.getElementById('searchInput').value = '';
        filterServices('');
    }
}

function clearSearch() {
    document.getElementById('searchInput').value = '';
    filterServices('');
    document.getElementById('searchBar').style.display = 'none';
}

document.getElementById('searchInput')?.addEventListener('input', (e) => {
    filterServices(e.target.value);
});

function filterServices(query) {
    if (!allServices.length) return;
    
    const filtered = allServices.filter(service => 
        service.name.toLowerCase().includes(query.toLowerCase()) ||
        (service.description && service.description.toLowerCase().includes(query.toLowerCase()))
    );
    
    const servicesList = document.getElementById('servicesList');
    if (filtered.length === 0) {
        servicesList.innerHTML = '<div class="empty-state"><div class="empty-state-text">Ничего не найдено</div></div>';
        return;
    }
    
    servicesList.innerHTML = filtered.map(service => `
        <div class="service-card" onclick="openBookingModal(${service.id}, '${service.name}', ${service.price})">
            <div class="service-header">
                <div class="service-name">${service.name}</div>
                <div class="service-price">${service.price}₽</div>
            </div>
            <div class="service-description">${service.description || ''}</div>
            <div class="service-meta">
                <span>⏱️ ${service.duration_minutes} мин</span>
            </div>
        </div>
    `).join('');
}

// Store services when loading (already done in loadServices function)

// Calendar state
let currentCalendarMonth = new Date().getMonth();
let currentCalendarYear = new Date().getFullYear();
let currentView = 'list';

// Switch View
function switchView(view) {
    currentView = view;
    
    document.querySelectorAll('.view-btn').forEach(btn => {
        btn.classList.remove('active');
        if (btn.dataset.view === view) {
            btn.classList.add('active');
        }
    });
    
    if (view === 'list') {
        document.getElementById('appointmentsList').style.display = 'block';
        document.getElementById('calendarView').style.display = 'none';
        filterAppointments(document.querySelector('.filter-btn.active')?.dataset.filter || 'all');
    } else {
        document.getElementById('appointmentsList').style.display = 'none';
        document.getElementById('calendarView').style.display = 'block';
        renderCalendar();
    }
}

// Render Calendar
function renderCalendar() {
    if (!window.allAppointments) return;
    
    const calendarGrid = document.getElementById('calendarGrid');
    const monthNames = ['Январь', 'Февраль', 'Март', 'Апрель', 'Май', 'Июнь', 
                        'Июль', 'Август', 'Сентябрь', 'Октябрь', 'Ноябрь', 'Декабрь'];
    
    document.getElementById('calendarMonth').textContent = `${monthNames[currentCalendarMonth]} ${currentCalendarYear}`;
    
    const firstDay = new Date(currentCalendarYear, currentCalendarMonth, 1);
    const lastDay = new Date(currentCalendarYear, currentCalendarMonth + 1, 0);
    const daysInMonth = lastDay.getDate();
    const startingDayOfWeek = firstDay.getDay();
    
    // Adjust for Monday as first day
    const adjustedStart = startingDayOfWeek === 0 ? 6 : startingDayOfWeek - 1;
    
    let calendarHTML = '<div class="calendar-weekdays"><div>Пн</div><div>Вт</div><div>Ср</div><div>Чт</div><div>Пт</div><div>Сб</div><div>Вс</div></div>';
    calendarHTML += '<div class="calendar-days">';
    
    // Empty cells for days before month starts
    for (let i = 0; i < adjustedStart; i++) {
        calendarHTML += '<div class="calendar-day empty"></div>';
    }
    
    // Days of the month
    for (let day = 1; day <= daysInMonth; day++) {
        const date = new Date(currentCalendarYear, currentCalendarMonth, day);
        const dateStr = date.toISOString().split('T')[0];
        
        // Find appointments for this day
        const dayAppointments = window.allAppointments.filter(apt => {
            const aptDate = new Date(apt.appointment_date).toISOString().split('T')[0];
            return aptDate === dateStr;
        });
        
        const hasAppointments = dayAppointments.length > 0;
        const isToday = dateStr === new Date().toISOString().split('T')[0];
        
        let dayClass = 'calendar-day';
        if (isToday) dayClass += ' today';
        if (hasAppointments) dayClass += ' has-appointments';
        
        calendarHTML += `
            <div class="${dayClass}" onclick="showDayAppointments('${dateStr}')">
                <div class="day-number">${day}</div>
                ${hasAppointments ? `<div class="day-appointments-count">${dayAppointments.length}</div>` : ''}
            </div>
        `;
    }
    
    calendarHTML += '</div>';
    calendarGrid.innerHTML = calendarHTML;
}

// Change Month
function changeMonth(direction) {
    currentCalendarMonth += direction;
    if (currentCalendarMonth < 0) {
        currentCalendarMonth = 11;
        currentCalendarYear--;
    } else if (currentCalendarMonth > 11) {
        currentCalendarMonth = 0;
        currentCalendarYear++;
    }
    renderCalendar();
}

// Show Day Appointments
function showDayAppointments(dateStr) {
    const dayAppointments = window.allAppointments.filter(apt => {
        const aptDate = new Date(apt.appointment_date).toISOString().split('T')[0];
        return aptDate === dateStr;
    });
    
    if (dayAppointments.length === 0) {
        showAlert('На этот день нет записей');
        return;
    }
    
    const date = new Date(dateStr);
    const dateFormatted = date.toLocaleDateString('ru-RU', { day: 'numeric', month: 'long', year: 'numeric' });
    
    let message = `Записи на ${dateFormatted}:\n\n`;
    dayAppointments.forEach(apt => {
        const time = new Date(apt.appointment_date).toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' });
        message += `${time} - ${apt.service_name}\n`;
    });
    
    showAlert(message);
}

// Filter Appointments
function filterAppointments(status) {
    if (!window.allAppointments) return;
    
    // Update active filter button
    document.querySelectorAll('.filter-btn').forEach(btn => {
        btn.classList.remove('active');
        if (btn.dataset.filter === status) {
            btn.classList.add('active');
        }
    });
    
    const filtered = status === 'all' 
        ? window.allAppointments 
        : window.allAppointments.filter(apt => apt.status === status);
    
    const appointmentsList = document.getElementById('appointmentsList');
    if (filtered.length === 0) {
        appointmentsList.innerHTML = '<div class="empty-state"><div class="empty-state-text">Нет записей</div></div>';
        return;
    }
    
    appointmentsList.innerHTML = filtered.map(apt => {
        const date = new Date(apt.appointment_date);
        const statusLabels = {
            'pending': 'Ожидает',
            'confirmed': 'Подтверждена',
            'completed': 'Завершена',
            'cancelled': 'Отменена'
        };
        
        const canCancel = apt.status === 'pending' || apt.status === 'confirmed';
        const canReview = apt.status === 'completed' && !apt.has_review;
        
        return `
            <div class="appointment-card" data-status="${apt.status}">
                <div class="appointment-header">
                    <div class="appointment-date">${formatDateTime(date)}</div>
                    <div class="appointment-status ${apt.status}">${statusLabels[apt.status] || apt.status}</div>
                </div>
                <div class="appointment-service">${apt.service_name}</div>
                <div class="appointment-price">${apt.final_price}₽</div>
                ${apt.master_notes ? `<div style="margin-top: 12px; padding-top: 12px; border-top: 1px solid var(--border-color); color: var(--text-secondary); font-size: 14px;">${apt.master_notes}</div>` : ''}
                <div class="appointment-actions">
                    ${canCancel ? `<button class="btn btn-danger btn-sm" onclick="cancelAppointment(${apt.id})">Отменить</button>` : ''}
                    ${canReview ? `<button class="btn btn-primary btn-sm" onclick="openReviewModal(${apt.id})">Оставить отзыв</button>` : ''}
                </div>
            </div>
        `;
    }).join('');
}

// Export Appointments
function exportAppointments() {
    if (!window.allAppointments || window.allAppointments.length === 0) {
        showAlert('Нет записей для экспорта');
        return;
    }
    
    // Show export options
    const exportMethod = confirm('Выберите способ экспорта:\n\nOK - Скачать файл .ics\nОтмена - Открыть в Google Calendar');
    
    if (exportMethod) {
        // Download .ics file
        let ical = 'BEGIN:VCALENDAR\n';
        ical += 'VERSION:2.0\n';
        ical += 'PRODID:-//Brow Bot//Appointments//EN\n';
        ical += 'CALSCALE:GREGORIAN\n';
        ical += 'METHOD:PUBLISH\n';
        
        window.allAppointments.forEach(apt => {
            if (apt.status === 'cancelled') return;
            
            const startDate = new Date(apt.appointment_date);
            const endDate = new Date(startDate.getTime() + 60 * 60 * 1000); // +1 hour
            
            const formatDate = (date) => {
                return date.toISOString().replace(/[-:]/g, '').split('.')[0] + 'Z';
            };
            
            ical += 'BEGIN:VEVENT\n';
            ical += `UID:appointment-${apt.id}@browbot\n`;
            ical += `DTSTART:${formatDate(startDate)}\n`;
            ical += `DTEND:${formatDate(endDate)}\n`;
            ical += `SUMMARY:${apt.service_name}\n`;
            ical += `DESCRIPTION:Запись на ${apt.service_name}. Цена: ${apt.final_price}₽\n`;
            ical += `STATUS:${apt.status === 'confirmed' ? 'CONFIRMED' : 'TENTATIVE'}\n`;
            ical += 'END:VEVENT\n';
        });
        
        ical += 'END:VCALENDAR';
        
        // Create download link
        const blob = new Blob([ical], { type: 'text/calendar;charset=utf-8' });
        const url = URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = url;
        link.download = `appointments-${new Date().toISOString().split('T')[0]}.ics`;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        URL.revokeObjectURL(url);
        
        showSuccess('Записи экспортированы в календарь!');
    } else {
        // Open in Google Calendar
        const appointments = window.allAppointments.filter(apt => apt.status !== 'cancelled');
        if (appointments.length === 0) {
            showAlert('Нет записей для экспорта');
            return;
        }
        
        // Create Google Calendar URL for first appointment (or all if single)
        const firstApt = appointments[0];
        const startDate = new Date(firstApt.appointment_date);
        const endDate = new Date(startDate.getTime() + 60 * 60 * 1000);
        
        const formatGoogleDate = (date) => {
            return date.toISOString().replace(/[-:]/g, '').split('.')[0] + 'Z';
        };
        
        const googleCalendarUrl = `https://calendar.google.com/calendar/render?action=TEMPLATE&text=${encodeURIComponent(firstApt.service_name)}&dates=${formatGoogleDate(startDate)}/${formatGoogleDate(endDate)}&details=${encodeURIComponent(`Запись на ${firstApt.service_name}. Цена: ${firstApt.final_price}₽`)}`;
        
        window.open(googleCalendarUrl, '_blank');
        showSuccess('Открыт Google Calendar!');
    }
}

// Theme Toggle
function toggleTheme() {
    const body = document.body;
    const currentTheme = body.classList.contains('dark-theme') ? 'dark' : 'light';
    const newTheme = currentTheme === 'light' ? 'dark' : 'light';
    
    body.classList.remove('dark-theme', 'light-theme');
    body.classList.add(`${newTheme}-theme`);
    
    localStorage.setItem('theme', newTheme);
    
    const themeToggle = document.getElementById('themeToggle');
    themeToggle.textContent = newTheme === 'dark' ? '☀️' : '🌙';
}

// Load saved theme
document.addEventListener('DOMContentLoaded', () => {
    const savedTheme = localStorage.getItem('theme') || 'light';
    document.body.classList.add(`${savedTheme}-theme`);
    const themeToggle = document.getElementById('themeToggle');
    if (themeToggle) {
        themeToggle.textContent = savedTheme === 'dark' ? '☀️' : '🌙';
    }
});

// Close modal on outside click
document.getElementById('bookingModal')?.addEventListener('click', (e) => {
    if (e.target.id === 'bookingModal') {
        closeBookingModal();
    }
});

document.getElementById('reviewModal')?.addEventListener('click', (e) => {
    if (e.target.id === 'reviewModal') {
        closeReviewModal();
    }
});

// Load Portfolio
async function loadPortfolio() {
    try {
        const response = await fetchWithRetry(`${API_BASE}/api/portfolio`);
        if (!response.ok) throw new Error('Failed to fetch portfolio');
        const portfolio = await response.json();
        
        const portfolioGrid = document.getElementById('portfolioGrid');
        if (portfolio.length === 0) {
            portfolioGrid.innerHTML = '<div class="empty-state"><div class="empty-state-icon">📸</div><div class="empty-state-text">Портфолио пока пусто</div></div>';
            return;
        }
        
        portfolioGrid.innerHTML = portfolio.map(item => `
            <div class="portfolio-item" onclick="openPortfolioModal('${item.title}', '${item.photo_url}', '${item.description || ''}')">
                <img src="${item.photo_url}" alt="${item.title}" loading="lazy" />
                <div class="portfolio-overlay">
                    <h4>${item.title}</h4>
                    ${item.category ? `<span class="portfolio-category">${item.category}</span>` : ''}
                </div>
            </div>
        `).join('');
    } catch (error) {
        console.error('Error loading portfolio:', error);
        document.getElementById('portfolioGrid').innerHTML = '<div class="empty-state"><div class="empty-state-text">Ошибка загрузки портфолио</div></div>';
    }
}

// Open Portfolio Modal
function openPortfolioModal(title, imageUrl, description) {
    document.getElementById('portfolioModalTitle').textContent = title;
    document.getElementById('portfolioModalImage').src = imageUrl;
    document.getElementById('portfolioModalDescription').textContent = description || '';
    document.getElementById('portfolioModal').classList.add('active');
}

// Close Portfolio Modal
function closePortfolioModal() {
    document.getElementById('portfolioModal').classList.remove('active');
}

// Load Chat
async function loadChat() {
    if (!currentUser) return;
    
    try {
        const response = await fetchWithRetry(`${API_BASE}/api/chat?telegram_id=${currentUser.telegram_id}`);
        if (!response.ok) throw new Error('Failed to fetch chat messages');
        const messages = await response.json();
        
        const chatMessages = document.getElementById('chatMessages');
        if (messages.length === 0) {
            chatMessages.innerHTML = '<div class="empty-state"><div class="empty-state-text">Нет сообщений</div></div>';
            return;
        }
        
        chatMessages.innerHTML = messages.map(msg => {
            const date = new Date(msg.created_at);
            return `
                <div class="chat-message ${msg.is_from_master ? 'from-master' : 'from-user'}">
                    <div class="chat-message-content">${msg.message}</div>
                    <div class="chat-message-time">${formatDateTime(date)}</div>
                </div>
            `;
        }).join('');
        
        // Scroll to bottom
        chatMessages.scrollTop = chatMessages.scrollHeight;
    } catch (error) {
        console.error('Error loading chat:', error);
        document.getElementById('chatMessages').innerHTML = '<div class="empty-state"><div class="empty-state-text">Ошибка загрузки сообщений</div></div>';
    }
}

// Send Chat Message
async function sendChatMessage() {
    if (!currentUser) return;
    
    const input = document.getElementById('chatInput');
    const message = input.value.trim();
    
    if (!message) return;
    
    try {
        showLoading();
        const response = await fetchWithRetry(`${API_BASE}/api/chat`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                telegram_id: currentUser.telegram_id,
                message: message
            })
        });
        
        const result = await response.json();
        input.value = '';
        await loadChat();
        showSuccess('Сообщение отправлено');
    } catch (error) {
        console.error('Error sending message:', error);
        showError('Ошибка: ' + error.message);
    } finally {
        hideLoading();
    }
}

// Export Functions
async function exportAppointmentsData(format) {
    if (!currentUser) return;
    
    const dateFrom = document.getElementById('exportDateFrom').value;
    const dateTo = document.getElementById('exportDateTo').value;
    
    let url = `${API_BASE}/api/master/export/appointments?telegram_id=${currentUser.telegram_id}&format=${format}`;
    if (dateFrom) url += `&date_from=${dateFrom}`;
    if (dateTo) url += `&date_to=${dateTo}`;
    
    try {
        showLoading();
        const response = await fetch(url);
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Ошибка экспорта');
        }
        
        const blob = await response.blob();
        const downloadUrl = window.URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = downloadUrl;
        link.download = response.headers.get('Content-Disposition')?.split('filename=')[1] || `appointments.${format === 'csv' ? 'csv' : 'xlsx'}`;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        window.URL.revokeObjectURL(downloadUrl);
        
        showSuccess('Данные экспортированы!');
    } catch (error) {
        console.error('Error exporting data:', error);
        showError('Ошибка: ' + error.message);
    } finally {
        hideLoading();
    }
}

async function exportClientsData() {
    if (!currentUser) return;
    
    const url = `${API_BASE}/api/master/export/clients?telegram_id=${currentUser.telegram_id}&format=csv`;
    
    try {
        showLoading();
        const response = await fetch(url);
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Ошибка экспорта');
        }
        
        const blob = await response.blob();
        const downloadUrl = window.URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = downloadUrl;
        link.download = response.headers.get('Content-Disposition')?.split('filename=')[1] || 'clients.csv';
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        window.URL.revokeObjectURL(downloadUrl);
        
        showSuccess('Данные экспортированы!');
    } catch (error) {
        console.error('Error exporting clients:', error);
        showError('Ошибка: ' + error.message);
    } finally {
        hideLoading();
    }
}

// Chart rendering
let revenueChartInstance = null;
let appointmentsChartInstance = null;
let servicesChartInstance = null;

function renderCharts(stats) {
    // Destroy existing charts if they exist
    if (revenueChartInstance) revenueChartInstance.destroy();
    if (appointmentsChartInstance) appointmentsChartInstance.destroy();
    if (servicesChartInstance) servicesChartInstance.destroy();
    
    // Revenue Chart
    const revenueCtx = document.getElementById('revenueChart');
    if (revenueCtx && typeof Chart !== 'undefined') {
        revenueChartInstance = new Chart(revenueCtx, {
            type: 'line',
            data: {
                labels: stats.daily_stats.map(d => d.date_label),
                datasets: [{
                    label: 'Доход (₽)',
                    data: stats.daily_stats.map(d => d.revenue),
                    borderColor: 'rgb(255, 107, 157)',
                    backgroundColor: 'rgba(255, 107, 157, 0.1)',
                    tension: 0.4,
                    fill: true
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: true,
                        position: 'top'
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            callback: function(value) {
                                return value + '₽';
                            }
                        }
                    }
                }
            }
        });
    }
    
    // Appointments Chart
    const appointmentsCtx = document.getElementById('appointmentsChart');
    if (appointmentsCtx && typeof Chart !== 'undefined') {
        appointmentsChartInstance = new Chart(appointmentsCtx, {
            type: 'bar',
            data: {
                labels: stats.daily_stats.map(d => d.date_label),
                datasets: [{
                    label: 'Записи',
                    data: stats.daily_stats.map(d => d.appointments),
                    backgroundColor: 'rgba(255, 107, 157, 0.6)',
                    borderColor: 'rgb(255, 107, 157)',
                    borderWidth: 2
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: true,
                        position: 'top'
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            stepSize: 1
                        }
                    }
                }
            }
        });
    }
    
    // Services Chart
    if (stats.popular_services && stats.popular_services.length > 0) {
        const servicesCtx = document.getElementById('servicesChart');
        if (servicesCtx && typeof Chart !== 'undefined') {
            servicesChartInstance = new Chart(servicesCtx, {
                type: 'doughnut',
                data: {
                    labels: stats.popular_services.map(s => s.name),
                    datasets: [{
                        label: 'Записей',
                        data: stats.popular_services.map(s => s.count),
                        backgroundColor: [
                            'rgba(255, 107, 157, 0.8)',
                            'rgba(255, 159, 64, 0.8)',
                            'rgba(75, 192, 192, 0.8)',
                            'rgba(54, 162, 235, 0.8)',
                            'rgba(153, 102, 255, 0.8)'
                        ],
                        borderColor: [
                            'rgb(255, 107, 157)',
                            'rgb(255, 159, 64)',
                            'rgb(75, 192, 192)',
                            'rgb(54, 162, 235)',
                            'rgb(153, 102, 255)'
                        ],
                        borderWidth: 2
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            display: true,
                            position: 'bottom'
                        }
                    }
                }
            });
        }
    }
}

// Load Subscriptions
async function loadSubscriptions() {
    if (!currentUser) return;
    
    try {
        const response = await fetchWithRetry(`${API_BASE}/api/subscriptions?telegram_id=${currentUser.telegram_id}`);
        if (!response.ok) throw new Error('Failed to fetch subscriptions');
        const subscriptions = await response.json();
        
        const subscriptionsList = document.getElementById('subscriptionsList');
        if (subscriptions.length === 0) {
            subscriptionsList.innerHTML = '<div class="empty-state"><div class="empty-state-text">У вас нет абонементов</div></div>';
            return;
        }
        
        subscriptionsList.innerHTML = subscriptions.map(sub => `
            <div class="subscription-card">
                <div class="subscription-header">
                    <h4>${sub.service_name}</h4>
                    <div class="subscription-progress">
                        ${sub.used_sessions}/${sub.total_sessions} сеансов
                    </div>
                </div>
                <div class="subscription-progress-bar">
                    <div class="subscription-progress-fill" style="width: ${(sub.used_sessions / sub.total_sessions) * 100}%"></div>
                </div>
                <div class="subscription-info">
                    <span>Осталось: ${sub.remaining_sessions} сеансов</span>
                    ${sub.expires_at ? `<span>Действует до: ${new Date(sub.expires_at).toLocaleDateString('ru-RU')}</span>` : ''}
                </div>
            </div>
        `).join('');
    } catch (error) {
        console.error('Error loading subscriptions:', error);
        document.getElementById('subscriptionsList').innerHTML = '<div class="empty-state"><div class="empty-state-text">Ошибка загрузки</div></div>';
    }
}

// Load Loyalty
async function loadLoyalty() {
    if (!currentUser) return;
    
    try {
        const response = await fetchWithRetry(`${API_BASE}/api/loyalty?telegram_id=${currentUser.telegram_id}`);
        if (!response.ok) throw new Error('Failed to fetch loyalty info');
        const loyalty = await response.json();
        
        const loyaltyInfo = document.getElementById('loyaltyInfo');
        const levelNames = {
            'bronze': 'Бронза',
            'silver': 'Серебро',
            'gold': 'Золото',
            'platinum': 'Платина'
        };
        
        loyaltyInfo.innerHTML = `
            <div class="loyalty-card">
                <div class="loyalty-level ${loyalty.level}">
                    <div class="loyalty-level-name">${levelNames[loyalty.level] || loyalty.level}</div>
                </div>
                <div class="loyalty-points">
                    <div class="loyalty-points-value">${loyalty.current_points}</div>
                    <div class="loyalty-points-label">баллов</div>
                </div>
                <div class="loyalty-stats">
                    <div>Всего накоплено: ${loyalty.total_points}</div>
                    <div>Потрачено: ${loyalty.spent_points}</div>
                </div>
            </div>
        `;
    } catch (error) {
        console.error('Error loading loyalty:', error);
        document.getElementById('loyaltyInfo').innerHTML = '<div class="empty-state"><div class="empty-state-text">Ошибка загрузки</div></div>';
    }
}

// Apply Promo Code
async function applyPromoCode() {
    if (!currentUser) return;
    
    const code = document.getElementById('promoCodeInput').value.trim().toUpperCase();
    if (!code) {
        showError('Введите промокод');
        return;
    }
    
    try {
        showLoading();
        const response = await fetchWithRetry(`${API_BASE}/api/promo-codes/validate?code=${code}&telegram_id=${currentUser.telegram_id}`);
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Промокод недействителен');
        }
        
        const promo = await response.json();
        showSuccess(`Промокод "${code}" применен! Скидка: ${promo.discount_percent || promo.discount_amount}${promo.discount_percent ? '%' : '₽'}`);
        document.getElementById('promoCodeInput').value = '';
    } catch (error) {
        console.error('Error applying promo code:', error);
        showError('Ошибка: ' + error.message);
    } finally {
        hideLoading();
    }
}

// Export Functions
async function exportAppointmentsData(format) {
    if (!currentUser) return;
    
    const dateFrom = document.getElementById('exportDateFrom').value;
    const dateTo = document.getElementById('exportDateTo').value;
    
    let url = `${API_BASE}/api/master/export/appointments?telegram_id=${currentUser.telegram_id}&format=${format}`;
    if (dateFrom) url += `&date_from=${dateFrom}`;
    if (dateTo) url += `&date_to=${dateTo}`;
    
    try {
        showLoading();
        const response = await fetch(url);
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Ошибка экспорта');
        }
        
        const blob = await response.blob();
        const downloadUrl = window.URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = downloadUrl;
        link.download = response.headers.get('Content-Disposition')?.split('filename=')[1] || `appointments.${format === 'csv' ? 'csv' : 'xlsx'}`;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        window.URL.revokeObjectURL(downloadUrl);
        
        showSuccess('Данные экспортированы!');
    } catch (error) {
        console.error('Error exporting data:', error);
        showError('Ошибка: ' + error.message);
    } finally {
        hideLoading();
    }
}

async function exportClientsData() {
    if (!currentUser) return;
    
    const url = `${API_BASE}/api/master/export/clients?telegram_id=${currentUser.telegram_id}&format=csv`;
    
    try {
        showLoading();
        const response = await fetch(url);
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Ошибка экспорта');
        }
        
        const blob = await response.blob();
        const downloadUrl = window.URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = downloadUrl;
        link.download = response.headers.get('Content-Disposition')?.split('filename=')[1] || 'clients.csv';
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        window.URL.revokeObjectURL(downloadUrl);
        
        showSuccess('Данные экспортированы!');
    } catch (error) {
        console.error('Error exporting clients:', error);
        showError('Ошибка: ' + error.message);
    } finally {
        hideLoading();
    }
}

// Chart rendering
let revenueChartInstance = null;
let appointmentsChartInstance = null;
let servicesChartInstance = null;

function renderCharts(stats) {
    // Destroy existing charts if they exist
    if (revenueChartInstance) revenueChartInstance.destroy();
    if (appointmentsChartInstance) appointmentsChartInstance.destroy();
    if (servicesChartInstance) servicesChartInstance.destroy();
    
    // Revenue Chart
    const revenueCtx = document.getElementById('revenueChart');
    if (revenueCtx && typeof Chart !== 'undefined') {
        revenueChartInstance = new Chart(revenueCtx, {
            type: 'line',
            data: {
                labels: stats.daily_stats.map(d => d.date_label),
                datasets: [{
                    label: 'Доход (₽)',
                    data: stats.daily_stats.map(d => d.revenue),
                    borderColor: 'rgb(255, 107, 157)',
                    backgroundColor: 'rgba(255, 107, 157, 0.1)',
                    tension: 0.4,
                    fill: true
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: true,
                        position: 'top'
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            callback: function(value) {
                                return value + '₽';
                            }
                        }
                    }
                }
            }
        });
    }
    
    // Appointments Chart
    const appointmentsCtx = document.getElementById('appointmentsChart');
    if (appointmentsCtx && typeof Chart !== 'undefined') {
        appointmentsChartInstance = new Chart(appointmentsCtx, {
            type: 'bar',
            data: {
                labels: stats.daily_stats.map(d => d.date_label),
                datasets: [{
                    label: 'Записи',
                    data: stats.daily_stats.map(d => d.appointments),
                    backgroundColor: 'rgba(255, 107, 157, 0.6)',
                    borderColor: 'rgb(255, 107, 157)',
                    borderWidth: 2
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: true,
                        position: 'top'
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            stepSize: 1
                        }
                    }
                }
            }
        });
    }
    
    // Services Chart
    if (stats.popular_services && stats.popular_services.length > 0) {
        const servicesCtx = document.getElementById('servicesChart');
        if (servicesCtx && typeof Chart !== 'undefined') {
            servicesChartInstance = new Chart(servicesCtx, {
                type: 'doughnut',
                data: {
                    labels: stats.popular_services.map(s => s.name),
                    datasets: [{
                        label: 'Записей',
                        data: stats.popular_services.map(s => s.count),
                        backgroundColor: [
                            'rgba(255, 107, 157, 0.8)',
                            'rgba(255, 159, 64, 0.8)',
                            'rgba(75, 192, 192, 0.8)',
                            'rgba(54, 162, 235, 0.8)',
                            'rgba(153, 102, 255, 0.8)'
                        ],
                        borderColor: [
                            'rgb(255, 107, 157)',
                            'rgb(255, 159, 64)',
                            'rgb(75, 192, 192)',
                            'rgb(54, 162, 235)',
                            'rgb(153, 102, 255)'
                        ],
                        borderWidth: 2
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            display: true,
                            position: 'bottom'
                        }
                    }
                }
            });
        }
    }
}

// Language Functions
function changeLanguage() {
    document.getElementById('languageModal').classList.add('active');
}

function closeLanguageModal() {
    document.getElementById('languageModal').classList.remove('active');
}

async function setLanguage(lang) {
    try {
        // Save language preference
        localStorage.setItem('language', lang);
        document.documentElement.lang = lang;
        
        // Reload page to apply translations (or update UI dynamically)
        showSuccess('Язык изменен');
        closeLanguageModal();
        
        // In a real app, you would reload translations here
        // For now, just update the UI language attribute
    } catch (error) {
        console.error('Error setting language:', error);
        showError('Ошибка изменения языка');
    }
}

// Load saved language
document.addEventListener('DOMContentLoaded', () => {
    const savedLang = localStorage.getItem('language') || 'ru';
    document.documentElement.lang = savedLang;
});

// Close modals on outside click
document.getElementById('languageModal')?.addEventListener('click', (e) => {
    if (e.target.id === 'languageModal') {
        closeLanguageModal();
    }
});

document.getElementById('portfolioModal')?.addEventListener('click', (e) => {
    if (e.target.id === 'portfolioModal') {
        closePortfolioModal();
    }
});

document.getElementById('addPortfolioModal')?.addEventListener('click', (e) => {
    if (e.target.id === 'addPortfolioModal') {
        closeAddPortfolioModal();
    }
});

document.getElementById('addPromocodeModal')?.addEventListener('click', (e) => {
    if (e.target.id === 'addPromocodeModal') {
        closeAddPromocodeModal();
    }
});

document.getElementById('addServiceModal')?.addEventListener('click', (e) => {
    if (e.target.id === 'addServiceModal') {
        closeAddServiceModal();
    }
});

document.getElementById('masterChatModal')?.addEventListener('click', (e) => {
    if (e.target.id === 'masterChatModal') {
        closeMasterChatModal();
    }
});

document.getElementById('masterNotesModal')?.addEventListener('click', (e) => {
    if (e.target.id === 'masterNotesModal') {
        closeMasterNotesModal();
    }
});

// Master Tab Management
let currentMasterTab = 'stats';
let currentMasterChatUserId = null;
let currentAppointmentId = null;

function switchMasterTab(tabName) {
    currentMasterTab = tabName;
    
    // Update buttons
    document.querySelectorAll('.master-tab-btn').forEach(btn => {
        btn.classList.remove('active');
        if (btn.dataset.masterTab === tabName) {
            btn.classList.add('active');
        }
    });
    
    // Update content
    document.querySelectorAll('.master-tab-content').forEach(content => {
        content.classList.remove('active');
    });
    document.getElementById(`master-${tabName}-tab`).classList.add('active');
    
    // Load data for tab
    if (tabName === 'stats') {
        loadMasterStats();
    } else if (tabName === 'appointments') {
        loadMasterAppointments();
    } else if (tabName === 'chat') {
        loadMasterChatList();
    } else if (tabName === 'portfolio') {
        loadMasterPortfolio();
    } else if (tabName === 'promocodes') {
        loadMasterPromocodes();
    } else if (tabName === 'services') {
        loadMasterServices();
    } else if (tabName === 'export') {
        // Export tab doesn't need loading
    }
}

// Load Master Stats
async function loadMasterStats() {
    if (!currentUser) return;
    
    try {
        const response = await fetchWithRetry(`${API_BASE}/api/master/stats?telegram_id=${currentUser.telegram_id}`);
        if (!response.ok) throw new Error('Failed to fetch master stats');
        const stats = await response.json();
        
        const masterStats = document.getElementById('masterStats');
        masterStats.innerHTML = `
            <div class="stats-grid">
                <div class="stat-card">
                    <div class="stat-value">${stats.total_appointments}</div>
                    <div class="stat-label">Всего записей</div>
                </div>
                <div class="stat-card">
                    <div class="stat-value">${stats.weekly_appointments || 0}</div>
                    <div class="stat-label">За неделю</div>
                </div>
                <div class="stat-card">
                    <div class="stat-value">${stats.monthly_appointments}</div>
                    <div class="stat-label">За месяц</div>
                </div>
                <div class="stat-card">
                    <div class="stat-value">${stats.completed_appointments}</div>
                    <div class="stat-label">Завершено</div>
                </div>
                <div class="stat-card">
                    <div class="stat-value">${stats.total_clients}</div>
                    <div class="stat-label">Клиентов</div>
                </div>
                <div class="stat-card">
                    <div class="stat-value">${Math.round(stats.total_revenue)}₽</div>
                    <div class="stat-label">Общий доход</div>
                </div>
                <div class="stat-card">
                    <div class="stat-value">${Math.round(stats.weekly_revenue || 0)}₽</div>
                    <div class="stat-label">Доход за неделю</div>
                </div>
                <div class="stat-card">
                    <div class="stat-value">${Math.round(stats.monthly_revenue)}₽</div>
                    <div class="stat-label">Доход за месяц</div>
                </div>
                <div class="stat-card">
                    <div class="stat-value">${stats.average_rating.toFixed(1)}⭐</div>
                    <div class="stat-label">Средний рейтинг</div>
                </div>
                <div class="stat-card">
                    <div class="stat-value">${stats.new_clients}</div>
                    <div class="stat-label">Новых за месяц</div>
                </div>
            </div>
            ${stats.popular_services && stats.popular_services.length > 0 ? `
                <div class="popular-services" style="margin-top: 24px;">
                    <h3>Популярные услуги</h3>
                    <div class="services-list">
                        ${stats.popular_services.map(s => `
                            <div class="service-item">
                                <span>${s.name}</span>
                                <span class="service-count">${s.count} записей</span>
                            </div>
                        `).join('')}
                    </div>
                </div>
            ` : ''}
        `;
        
        // Render charts if data available
        if (stats.daily_stats && stats.daily_stats.length > 0) {
            document.getElementById('chartsContainer').style.display = 'block';
            renderCharts(stats);
        }
    } catch (error) {
        console.error('Error loading master stats:', error);
        document.getElementById('masterStats').innerHTML = '<div class="empty-state"><div class="empty-state-text">Ошибка загрузки статистики</div></div>';
    }
}

// Load Master Appointments
async function loadMasterAppointments() {
    if (!currentUser) return;
    
    try {
        const dateFilter = document.getElementById('masterDateFilter')?.value || '';
        const statusFilter = document.getElementById('masterStatusFilter')?.value || '';
        
        let url = `${API_BASE}/api/master/appointments?telegram_id=${currentUser.telegram_id}`;
        if (dateFilter) url += `&date=${dateFilter}`;
        if (statusFilter) url += `&status=${statusFilter}`;
        
        const response = await fetchWithRetry(url);
        if (!response.ok) throw new Error('Failed to fetch master appointments');
        const appointments = await response.json();
        
        const appointmentsList = document.getElementById('masterAppointmentsList');
        if (appointments.length === 0) {
            appointmentsList.innerHTML = '<div class="empty-state"><div class="empty-state-text">Нет записей</div></div>';
            return;
        }
        
        appointmentsList.innerHTML = appointments.map(apt => {
            const date = new Date(apt.appointment_date);
            const statusLabels = {
                'pending': 'Ожидает',
                'confirmed': 'Подтверждена',
                'completed': 'Завершена',
                'cancelled': 'Отменена'
            };
            
            return `
                <div class="appointment-card master-appointment-card">
                    <div class="appointment-header">
                        <div class="appointment-date">${formatDateTime(date)}</div>
                        <div class="appointment-status ${apt.status}">${statusLabels[apt.status] || apt.status}</div>
                    </div>
                    <div class="appointment-service">${apt.service_name}</div>
                    <div class="appointment-client">
                        <strong>Клиент:</strong> ${apt.user_name}
                        ${apt.user_phone ? `<br><strong>Телефон:</strong> ${apt.user_phone}` : ''}
                    </div>
                    <div class="appointment-price">${apt.final_price}₽</div>
                    ${apt.master_notes ? `<div class="appointment-notes"><strong>Заметки:</strong> ${apt.master_notes}</div>` : ''}
                    <div class="appointment-actions">
                        ${apt.status === 'pending' ? `
                            <button class="btn btn-success btn-sm" onclick="confirmMasterAppointment(${apt.id})">Подтвердить</button>
                        ` : ''}
                        ${apt.status === 'confirmed' || apt.status === 'pending' ? `
                            <button class="btn btn-primary btn-sm" onclick="completeMasterAppointment(${apt.id})">Завершить</button>
                        ` : ''}
                        <button class="btn btn-secondary btn-sm" onclick="openMasterNotesModal(${apt.id})">Заметки</button>
                    </div>
                </div>
            `;
        }).join('');
    } catch (error) {
        console.error('Error loading master appointments:', error);
        document.getElementById('masterAppointmentsList').innerHTML = '<div class="empty-state"><div class="empty-state-text">Ошибка загрузки</div></div>';
    }
}

function clearMasterDateFilter() {
    document.getElementById('masterDateFilter').value = '';
    loadMasterAppointments();
}

// Master Appointment Actions
async function confirmMasterAppointment(appointmentId) {
    if (!currentUser) return;
    
    try {
        showLoading();
        const response = await fetchWithRetry(`${API_BASE}/api/master/appointments/${appointmentId}/confirm`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                telegram_id: currentUser.telegram_id
            })
        });
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Ошибка подтверждения');
        }
        
        showSuccess('Запись подтверждена!');
        await loadMasterAppointments();
    } catch (error) {
        console.error('Error confirming appointment:', error);
        showError('Ошибка: ' + error.message);
    } finally {
        hideLoading();
    }
}

// Export Functions
async function exportAppointmentsData(format) {
    if (!currentUser) return;
    
    const dateFrom = document.getElementById('exportDateFrom').value;
    const dateTo = document.getElementById('exportDateTo').value;
    
    let url = `${API_BASE}/api/master/export/appointments?telegram_id=${currentUser.telegram_id}&format=${format}`;
    if (dateFrom) url += `&date_from=${dateFrom}`;
    if (dateTo) url += `&date_to=${dateTo}`;
    
    try {
        showLoading();
        const response = await fetch(url);
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Ошибка экспорта');
        }
        
        const blob = await response.blob();
        const downloadUrl = window.URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = downloadUrl;
        link.download = response.headers.get('Content-Disposition')?.split('filename=')[1] || `appointments.${format === 'csv' ? 'csv' : 'xlsx'}`;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        window.URL.revokeObjectURL(downloadUrl);
        
        showSuccess('Данные экспортированы!');
    } catch (error) {
        console.error('Error exporting data:', error);
        showError('Ошибка: ' + error.message);
    } finally {
        hideLoading();
    }
}

async function exportClientsData() {
    if (!currentUser) return;
    
    const url = `${API_BASE}/api/master/export/clients?telegram_id=${currentUser.telegram_id}&format=csv`;
    
    try {
        showLoading();
        const response = await fetch(url);
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Ошибка экспорта');
        }
        
        const blob = await response.blob();
        const downloadUrl = window.URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = downloadUrl;
        link.download = response.headers.get('Content-Disposition')?.split('filename=')[1] || 'clients.csv';
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        window.URL.revokeObjectURL(downloadUrl);
        
        showSuccess('Данные экспортированы!');
    } catch (error) {
        console.error('Error exporting clients:', error);
        showError('Ошибка: ' + error.message);
    } finally {
        hideLoading();
    }
}

// Chart rendering
let revenueChartInstance = null;
let appointmentsChartInstance = null;
let servicesChartInstance = null;

function renderCharts(stats) {
    // Destroy existing charts if they exist
    if (revenueChartInstance) revenueChartInstance.destroy();
    if (appointmentsChartInstance) appointmentsChartInstance.destroy();
    if (servicesChartInstance) servicesChartInstance.destroy();
    
    // Revenue Chart
    const revenueCtx = document.getElementById('revenueChart');
    if (revenueCtx && typeof Chart !== 'undefined') {
        revenueChartInstance = new Chart(revenueCtx, {
            type: 'line',
            data: {
                labels: stats.daily_stats.map(d => d.date_label),
                datasets: [{
                    label: 'Доход (₽)',
                    data: stats.daily_stats.map(d => d.revenue),
                    borderColor: 'rgb(255, 107, 157)',
                    backgroundColor: 'rgba(255, 107, 157, 0.1)',
                    tension: 0.4,
                    fill: true
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: true,
                        position: 'top'
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            callback: function(value) {
                                return value + '₽';
                            }
                        }
                    }
                }
            }
        });
    }
    
    // Appointments Chart
    const appointmentsCtx = document.getElementById('appointmentsChart');
    if (appointmentsCtx && typeof Chart !== 'undefined') {
        appointmentsChartInstance = new Chart(appointmentsCtx, {
            type: 'bar',
            data: {
                labels: stats.daily_stats.map(d => d.date_label),
                datasets: [{
                    label: 'Записи',
                    data: stats.daily_stats.map(d => d.appointments),
                    backgroundColor: 'rgba(255, 107, 157, 0.6)',
                    borderColor: 'rgb(255, 107, 157)',
                    borderWidth: 2
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: true,
                        position: 'top'
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            stepSize: 1
                        }
                    }
                }
            }
        });
    }
    
    // Services Chart
    if (stats.popular_services && stats.popular_services.length > 0) {
        const servicesCtx = document.getElementById('servicesChart');
        if (servicesCtx && typeof Chart !== 'undefined') {
            servicesChartInstance = new Chart(servicesCtx, {
                type: 'doughnut',
                data: {
                    labels: stats.popular_services.map(s => s.name),
                    datasets: [{
                        label: 'Записей',
                        data: stats.popular_services.map(s => s.count),
                        backgroundColor: [
                            'rgba(255, 107, 157, 0.8)',
                            'rgba(255, 159, 64, 0.8)',
                            'rgba(75, 192, 192, 0.8)',
                            'rgba(54, 162, 235, 0.8)',
                            'rgba(153, 102, 255, 0.8)'
                        ],
                        borderColor: [
                            'rgb(255, 107, 157)',
                            'rgb(255, 159, 64)',
                            'rgb(75, 192, 192)',
                            'rgb(54, 162, 235)',
                            'rgb(153, 102, 255)'
                        ],
                        borderWidth: 2
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            display: true,
                            position: 'bottom'
                        }
                    }
                }
            });
        }
    }
}

async function completeMasterAppointment(appointmentId) {
    if (!currentUser) return;
    
    if (!confirm('Завершить эту запись?')) return;
    
    try {
        showLoading();
        const response = await fetchWithRetry(`${API_BASE}/api/master/appointments/${appointmentId}/complete`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                telegram_id: currentUser.telegram_id
            })
        });
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Ошибка завершения записи');
        }
        
        const result = await response.json();
        showSuccess(result.message || 'Запись завершена! Баллы лояльности начислены.');
        await loadMasterAppointments();
        await loadMasterStats();
    } catch (error) {
        console.error('Error completing appointment:', error);
        showError('Ошибка: ' + error.message);
    } finally {
        hideLoading();
    }
}

// Export Functions
async function exportAppointmentsData(format) {
    if (!currentUser) return;
    
    const dateFrom = document.getElementById('exportDateFrom').value;
    const dateTo = document.getElementById('exportDateTo').value;
    
    let url = `${API_BASE}/api/master/export/appointments?telegram_id=${currentUser.telegram_id}&format=${format}`;
    if (dateFrom) url += `&date_from=${dateFrom}`;
    if (dateTo) url += `&date_to=${dateTo}`;
    
    try {
        showLoading();
        const response = await fetch(url);
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Ошибка экспорта');
        }
        
        const blob = await response.blob();
        const downloadUrl = window.URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = downloadUrl;
        link.download = response.headers.get('Content-Disposition')?.split('filename=')[1] || `appointments.${format === 'csv' ? 'csv' : 'xlsx'}`;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        window.URL.revokeObjectURL(downloadUrl);
        
        showSuccess('Данные экспортированы!');
    } catch (error) {
        console.error('Error exporting data:', error);
        showError('Ошибка: ' + error.message);
    } finally {
        hideLoading();
    }
}

async function exportClientsData() {
    if (!currentUser) return;
    
    const url = `${API_BASE}/api/master/export/clients?telegram_id=${currentUser.telegram_id}&format=csv`;
    
    try {
        showLoading();
        const response = await fetch(url);
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Ошибка экспорта');
        }
        
        const blob = await response.blob();
        const downloadUrl = window.URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = downloadUrl;
        link.download = response.headers.get('Content-Disposition')?.split('filename=')[1] || 'clients.csv';
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        window.URL.revokeObjectURL(downloadUrl);
        
        showSuccess('Данные экспортированы!');
    } catch (error) {
        console.error('Error exporting clients:', error);
        showError('Ошибка: ' + error.message);
    } finally {
        hideLoading();
    }
}

// Chart rendering
let revenueChartInstance = null;
let appointmentsChartInstance = null;
let servicesChartInstance = null;

function renderCharts(stats) {
    // Destroy existing charts if they exist
    if (revenueChartInstance) revenueChartInstance.destroy();
    if (appointmentsChartInstance) appointmentsChartInstance.destroy();
    if (servicesChartInstance) servicesChartInstance.destroy();
    
    // Revenue Chart
    const revenueCtx = document.getElementById('revenueChart');
    if (revenueCtx && typeof Chart !== 'undefined') {
        revenueChartInstance = new Chart(revenueCtx, {
            type: 'line',
            data: {
                labels: stats.daily_stats.map(d => d.date_label),
                datasets: [{
                    label: 'Доход (₽)',
                    data: stats.daily_stats.map(d => d.revenue),
                    borderColor: 'rgb(255, 107, 157)',
                    backgroundColor: 'rgba(255, 107, 157, 0.1)',
                    tension: 0.4,
                    fill: true
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: true,
                        position: 'top'
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            callback: function(value) {
                                return value + '₽';
                            }
                        }
                    }
                }
            }
        });
    }
    
    // Appointments Chart
    const appointmentsCtx = document.getElementById('appointmentsChart');
    if (appointmentsCtx && typeof Chart !== 'undefined') {
        appointmentsChartInstance = new Chart(appointmentsCtx, {
            type: 'bar',
            data: {
                labels: stats.daily_stats.map(d => d.date_label),
                datasets: [{
                    label: 'Записи',
                    data: stats.daily_stats.map(d => d.appointments),
                    backgroundColor: 'rgba(255, 107, 157, 0.6)',
                    borderColor: 'rgb(255, 107, 157)',
                    borderWidth: 2
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: true,
                        position: 'top'
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            stepSize: 1
                        }
                    }
                }
            }
        });
    }
    
    // Services Chart
    if (stats.popular_services && stats.popular_services.length > 0) {
        const servicesCtx = document.getElementById('servicesChart');
        if (servicesCtx && typeof Chart !== 'undefined') {
            servicesChartInstance = new Chart(servicesCtx, {
                type: 'doughnut',
                data: {
                    labels: stats.popular_services.map(s => s.name),
                    datasets: [{
                        label: 'Записей',
                        data: stats.popular_services.map(s => s.count),
                        backgroundColor: [
                            'rgba(255, 107, 157, 0.8)',
                            'rgba(255, 159, 64, 0.8)',
                            'rgba(75, 192, 192, 0.8)',
                            'rgba(54, 162, 235, 0.8)',
                            'rgba(153, 102, 255, 0.8)'
                        ],
                        borderColor: [
                            'rgb(255, 107, 157)',
                            'rgb(255, 159, 64)',
                            'rgb(75, 192, 192)',
                            'rgb(54, 162, 235)',
                            'rgb(153, 102, 255)'
                        ],
                        borderWidth: 2
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            display: true,
                            position: 'bottom'
                        }
                    }
                }
            });
        }
    }
}

// Master Notes
function openMasterNotesModal(appointmentId) {
    currentAppointmentId = appointmentId;
    document.getElementById('masterNotesInput').value = '';
    document.getElementById('masterNotesModal').classList.add('active');
}

function closeMasterNotesModal() {
    document.getElementById('masterNotesModal').classList.remove('active');
    currentAppointmentId = null;
}

async function saveMasterNotes() {
    if (!currentUser || !currentAppointmentId) return;
    
    const notes = document.getElementById('masterNotesInput').value.trim();
    
    try {
        showLoading();
        const response = await fetchWithRetry(`${API_BASE}/api/master/appointments/${currentAppointmentId}/notes`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                telegram_id: currentUser.telegram_id,
                notes: notes
            })
        });
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Ошибка сохранения заметок');
        }
        
        showSuccess('Заметки сохранены!');
        closeMasterNotesModal();
        await loadMasterAppointments();
    } catch (error) {
        console.error('Error saving notes:', error);
        showError('Ошибка: ' + error.message);
    } finally {
        hideLoading();
    }
}

// Export Functions
async function exportAppointmentsData(format) {
    if (!currentUser) return;
    
    const dateFrom = document.getElementById('exportDateFrom').value;
    const dateTo = document.getElementById('exportDateTo').value;
    
    let url = `${API_BASE}/api/master/export/appointments?telegram_id=${currentUser.telegram_id}&format=${format}`;
    if (dateFrom) url += `&date_from=${dateFrom}`;
    if (dateTo) url += `&date_to=${dateTo}`;
    
    try {
        showLoading();
        const response = await fetch(url);
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Ошибка экспорта');
        }
        
        const blob = await response.blob();
        const downloadUrl = window.URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = downloadUrl;
        link.download = response.headers.get('Content-Disposition')?.split('filename=')[1] || `appointments.${format === 'csv' ? 'csv' : 'xlsx'}`;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        window.URL.revokeObjectURL(downloadUrl);
        
        showSuccess('Данные экспортированы!');
    } catch (error) {
        console.error('Error exporting data:', error);
        showError('Ошибка: ' + error.message);
    } finally {
        hideLoading();
    }
}

async function exportClientsData() {
    if (!currentUser) return;
    
    const url = `${API_BASE}/api/master/export/clients?telegram_id=${currentUser.telegram_id}&format=csv`;
    
    try {
        showLoading();
        const response = await fetch(url);
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Ошибка экспорта');
        }
        
        const blob = await response.blob();
        const downloadUrl = window.URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = downloadUrl;
        link.download = response.headers.get('Content-Disposition')?.split('filename=')[1] || 'clients.csv';
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        window.URL.revokeObjectURL(downloadUrl);
        
        showSuccess('Данные экспортированы!');
    } catch (error) {
        console.error('Error exporting clients:', error);
        showError('Ошибка: ' + error.message);
    } finally {
        hideLoading();
    }
}

// Chart rendering
let revenueChartInstance = null;
let appointmentsChartInstance = null;
let servicesChartInstance = null;

function renderCharts(stats) {
    // Destroy existing charts if they exist
    if (revenueChartInstance) revenueChartInstance.destroy();
    if (appointmentsChartInstance) appointmentsChartInstance.destroy();
    if (servicesChartInstance) servicesChartInstance.destroy();
    
    // Revenue Chart
    const revenueCtx = document.getElementById('revenueChart');
    if (revenueCtx && typeof Chart !== 'undefined') {
        revenueChartInstance = new Chart(revenueCtx, {
            type: 'line',
            data: {
                labels: stats.daily_stats.map(d => d.date_label),
                datasets: [{
                    label: 'Доход (₽)',
                    data: stats.daily_stats.map(d => d.revenue),
                    borderColor: 'rgb(255, 107, 157)',
                    backgroundColor: 'rgba(255, 107, 157, 0.1)',
                    tension: 0.4,
                    fill: true
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: true,
                        position: 'top'
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            callback: function(value) {
                                return value + '₽';
                            }
                        }
                    }
                }
            }
        });
    }
    
    // Appointments Chart
    const appointmentsCtx = document.getElementById('appointmentsChart');
    if (appointmentsCtx && typeof Chart !== 'undefined') {
        appointmentsChartInstance = new Chart(appointmentsCtx, {
            type: 'bar',
            data: {
                labels: stats.daily_stats.map(d => d.date_label),
                datasets: [{
                    label: 'Записи',
                    data: stats.daily_stats.map(d => d.appointments),
                    backgroundColor: 'rgba(255, 107, 157, 0.6)',
                    borderColor: 'rgb(255, 107, 157)',
                    borderWidth: 2
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: true,
                        position: 'top'
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            stepSize: 1
                        }
                    }
                }
            }
        });
    }
    
    // Services Chart
    if (stats.popular_services && stats.popular_services.length > 0) {
        const servicesCtx = document.getElementById('servicesChart');
        if (servicesCtx && typeof Chart !== 'undefined') {
            servicesChartInstance = new Chart(servicesCtx, {
                type: 'doughnut',
                data: {
                    labels: stats.popular_services.map(s => s.name),
                    datasets: [{
                        label: 'Записей',
                        data: stats.popular_services.map(s => s.count),
                        backgroundColor: [
                            'rgba(255, 107, 157, 0.8)',
                            'rgba(255, 159, 64, 0.8)',
                            'rgba(75, 192, 192, 0.8)',
                            'rgba(54, 162, 235, 0.8)',
                            'rgba(153, 102, 255, 0.8)'
                        ],
                        borderColor: [
                            'rgb(255, 107, 157)',
                            'rgb(255, 159, 64)',
                            'rgb(75, 192, 192)',
                            'rgb(54, 162, 235)',
                            'rgb(153, 102, 255)'
                        ],
                        borderWidth: 2
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            display: true,
                            position: 'bottom'
                        }
                    }
                }
            });
        }
    }
}

// Master Chat List
async function loadMasterChatList() {
    if (!currentUser) return;
    
    try {
        const response = await fetchWithRetry(`${API_BASE}/api/master/chat/unread?telegram_id=${currentUser.telegram_id}`);
        if (!response.ok) throw new Error('Failed to fetch chat list');
        const messages = await response.json();
        
        const chatList = document.getElementById('masterChatList');
        
        // Group messages by user
        const userMessages = {};
        messages.forEach(msg => {
            if (!userMessages[msg.user_id]) {
                userMessages[msg.user_id] = {
                    user_name: msg.user_name,
                    messages: []
                };
            }
            userMessages[msg.user_id].messages.push(msg);
        });
        
        if (Object.keys(userMessages).length === 0) {
            chatList.innerHTML = '<div class="empty-state"><div class="empty-state-text">Нет непрочитанных сообщений</div></div>';
            return;
        }
        
        chatList.innerHTML = Object.entries(userMessages).map(([userId, data]) => `
            <div class="chat-list-item" onclick="openMasterChat(${userId}, '${data.user_name.replace(/'/g, "\\'")}')">
                <div class="chat-list-item-header">
                    <div class="chat-list-item-name">${data.user_name}</div>
                    <div class="chat-list-item-badge">${data.messages.length}</div>
                </div>
                <div class="chat-list-item-preview">${data.messages[0].message.substring(0, 50)}...</div>
            </div>
        `).join('');
    } catch (error) {
        console.error('Error loading master chat list:', error);
        document.getElementById('masterChatList').innerHTML = '<div class="empty-state"><div class="empty-state-text">Ошибка загрузки</div></div>';
    }
}

function openMasterChat(userId, userName) {
    currentMasterChatUserId = userId;
    document.getElementById('masterChatModalTitle').textContent = `Чат с ${userName}`;
    document.getElementById('masterChatModal').classList.add('active');
    loadMasterChatMessages(userId);
}

function closeMasterChatModal() {
    document.getElementById('masterChatModal').classList.remove('active');
    currentMasterChatUserId = null;
}

async function loadMasterChatMessages(userId) {
    if (!currentUser) return;
    
    try {
        // userId здесь - это user_id из базы, нужно получить telegram_id
        // Для упрощения, создадим отдельный endpoint или передадим user_id напрямую
        // Пока используем существующий endpoint, но нужно будет добавить новый
        const response = await fetchWithRetry(`${API_BASE}/api/master/chat/messages?user_id=${userId}&telegram_id=${currentUser.telegram_id}`);
        if (!response.ok) throw new Error('Failed to fetch chat messages');
        const messages = await response.json();
        
        const chatMessages = document.getElementById('masterChatMessages');
        if (messages.length === 0) {
            chatMessages.innerHTML = '<div class="empty-state"><div class="empty-state-text">Нет сообщений</div></div>';
            return;
        }
        
        chatMessages.innerHTML = messages.map(msg => {
            const date = new Date(msg.created_at);
            return `
                <div class="chat-message ${msg.is_from_master ? 'from-master' : 'from-user'}">
                    <div class="chat-message-content">${msg.message}</div>
                    <div class="chat-message-time">${formatDateTime(date)}</div>
                </div>
            `;
        }).join('');
        
        chatMessages.scrollTop = chatMessages.scrollHeight;
    } catch (error) {
        console.error('Error loading master chat messages:', error);
    }
}

async function sendMasterChatMessage() {
    if (!currentUser || !currentMasterChatUserId) return;
    
    const input = document.getElementById('masterChatInput');
    const message = input.value.trim();
    
    if (!message) return;
    
    try {
        showLoading();
        const response = await fetchWithRetry(`${API_BASE}/api/master/chat`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                telegram_id: currentUser.telegram_id,
                user_id: currentMasterChatUserId,
                message: message
            })
        });
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Ошибка отправки сообщения');
        }
        
        input.value = '';
        await loadMasterChatMessages(currentMasterChatUserId);
        await loadMasterChatList();
        showSuccess('Сообщение отправлено');
    } catch (error) {
        console.error('Error sending master chat message:', error);
        showError('Ошибка: ' + error.message);
    } finally {
        hideLoading();
    }
}

// Export Functions
async function exportAppointmentsData(format) {
    if (!currentUser) return;
    
    const dateFrom = document.getElementById('exportDateFrom').value;
    const dateTo = document.getElementById('exportDateTo').value;
    
    let url = `${API_BASE}/api/master/export/appointments?telegram_id=${currentUser.telegram_id}&format=${format}`;
    if (dateFrom) url += `&date_from=${dateFrom}`;
    if (dateTo) url += `&date_to=${dateTo}`;
    
    try {
        showLoading();
        const response = await fetch(url);
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Ошибка экспорта');
        }
        
        const blob = await response.blob();
        const downloadUrl = window.URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = downloadUrl;
        link.download = response.headers.get('Content-Disposition')?.split('filename=')[1] || `appointments.${format === 'csv' ? 'csv' : 'xlsx'}`;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        window.URL.revokeObjectURL(downloadUrl);
        
        showSuccess('Данные экспортированы!');
    } catch (error) {
        console.error('Error exporting data:', error);
        showError('Ошибка: ' + error.message);
    } finally {
        hideLoading();
    }
}

async function exportClientsData() {
    if (!currentUser) return;
    
    const url = `${API_BASE}/api/master/export/clients?telegram_id=${currentUser.telegram_id}&format=csv`;
    
    try {
        showLoading();
        const response = await fetch(url);
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Ошибка экспорта');
        }
        
        const blob = await response.blob();
        const downloadUrl = window.URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = downloadUrl;
        link.download = response.headers.get('Content-Disposition')?.split('filename=')[1] || 'clients.csv';
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        window.URL.revokeObjectURL(downloadUrl);
        
        showSuccess('Данные экспортированы!');
    } catch (error) {
        console.error('Error exporting clients:', error);
        showError('Ошибка: ' + error.message);
    } finally {
        hideLoading();
    }
}

// Chart rendering
let revenueChartInstance = null;
let appointmentsChartInstance = null;
let servicesChartInstance = null;

function renderCharts(stats) {
    // Destroy existing charts if they exist
    if (revenueChartInstance) revenueChartInstance.destroy();
    if (appointmentsChartInstance) appointmentsChartInstance.destroy();
    if (servicesChartInstance) servicesChartInstance.destroy();
    
    // Revenue Chart
    const revenueCtx = document.getElementById('revenueChart');
    if (revenueCtx && typeof Chart !== 'undefined') {
        revenueChartInstance = new Chart(revenueCtx, {
            type: 'line',
            data: {
                labels: stats.daily_stats.map(d => d.date_label),
                datasets: [{
                    label: 'Доход (₽)',
                    data: stats.daily_stats.map(d => d.revenue),
                    borderColor: 'rgb(255, 107, 157)',
                    backgroundColor: 'rgba(255, 107, 157, 0.1)',
                    tension: 0.4,
                    fill: true
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: true,
                        position: 'top'
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            callback: function(value) {
                                return value + '₽';
                            }
                        }
                    }
                }
            }
        });
    }
    
    // Appointments Chart
    const appointmentsCtx = document.getElementById('appointmentsChart');
    if (appointmentsCtx && typeof Chart !== 'undefined') {
        appointmentsChartInstance = new Chart(appointmentsCtx, {
            type: 'bar',
            data: {
                labels: stats.daily_stats.map(d => d.date_label),
                datasets: [{
                    label: 'Записи',
                    data: stats.daily_stats.map(d => d.appointments),
                    backgroundColor: 'rgba(255, 107, 157, 0.6)',
                    borderColor: 'rgb(255, 107, 157)',
                    borderWidth: 2
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: true,
                        position: 'top'
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            stepSize: 1
                        }
                    }
                }
            }
        });
    }
    
    // Services Chart
    if (stats.popular_services && stats.popular_services.length > 0) {
        const servicesCtx = document.getElementById('servicesChart');
        if (servicesCtx && typeof Chart !== 'undefined') {
            servicesChartInstance = new Chart(servicesCtx, {
                type: 'doughnut',
                data: {
                    labels: stats.popular_services.map(s => s.name),
                    datasets: [{
                        label: 'Записей',
                        data: stats.popular_services.map(s => s.count),
                        backgroundColor: [
                            'rgba(255, 107, 157, 0.8)',
                            'rgba(255, 159, 64, 0.8)',
                            'rgba(75, 192, 192, 0.8)',
                            'rgba(54, 162, 235, 0.8)',
                            'rgba(153, 102, 255, 0.8)'
                        ],
                        borderColor: [
                            'rgb(255, 107, 157)',
                            'rgb(255, 159, 64)',
                            'rgb(75, 192, 192)',
                            'rgb(54, 162, 235)',
                            'rgb(153, 102, 255)'
                        ],
                        borderWidth: 2
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            display: true,
                            position: 'bottom'
                        }
                    }
                }
            });
        }
    }
}

