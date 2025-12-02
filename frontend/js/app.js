// Cloudless Internet - Main Application
// Production-grade initialization and coordination

class CloudlessInternetApp {
    constructor() {
        this.isInitialized = false;
        this.deviceId = this.generateDeviceId();
        this.network = null;
        this.p2p = null;
        this.storage = null;
        this.ai = null;
        this.emergency = null;
        this.metrics = {
            startTime: Date.now(),
            messageCount: 0,
            fileCount: 0,
            bandwidthUsed: 0
        };
        
        this.init();
    }

    async init() {
        try {
            console.log('🌩️ Initializing Cloudless Internet...');
            
            // Initialize all components
            await this.initializeComponents();
            
            // Setup event listeners
            this.setupEventListeners();
            
            // Start real-time updates
            this.startRealTimeUpdates();
            
            // Load demo data
            await this.loadDemoData();
            
            this.isInitialized = true;
            console.log('✅ Cloudless Internet fully initialized');
            
            // Emit ready event
            this.emit('app:ready');
            
        } catch (error) {
            console.error('❌ Failed to initialize Cloudless Internet:', error);
            this.showError('Failed to initialize application. Please refresh the page.');
        }
    }

    async initializeComponents() {
        // Initialize Network Visualization
        this.network = new NetworkVisualization('network-canvas');
        await this.network.initialize();
        
        // Initialize P2P Messaging
        this.p2p = new P2PMessaging();
        await this.p2p.initialize();
        
        // Initialize Decentralized Storage
        this.storage = new DecentralizedStorage();
        await this.storage.initialize();
        
        // Initialize Edge AI
        this.ai = new EdgeAI();
        await this.ai.initialize();
        
        // Initialize Emergency Mode
        this.emergency = new EmergencyMode();
        await this.emergency.initialize();
    }

    setupEventListeners() {
        // Message sending
        document.getElementById('send-message')?.addEventListener('click', () => {
            this.sendMessage();
        });

        // File operations
        document.getElementById('upload-file')?.addEventListener('click', () => {
            this.storage.showFileDialog('upload');
        });

        document.getElementById('download-file')?.addEventListener('click', () => {
            this.storage.showFileDialog('download');
        });

        // AI processing
        document.getElementById('run-ai')?.addEventListener('click', () => {
            this.runAIQuery();
        });

        // Emergency mode
        document.getElementById('disaster-mode')?.addEventListener('click', () => {
            this.emergency.toggleDisasterMode();
        });

        document.getElementById('satellite-mode')?.addEventListener('click', () => {
            this.emergency.toggleSatelliteMode();
        });

        // Identity and Settings
        document.getElementById('identity-btn')?.addEventListener('click', () => {
            this.showIdentityDialog();
        });

        document.getElementById('settings-btn')?.addEventListener('click', () => {
            this.showSettingsDialog();
        });

        // Emergency alert
        document.getElementById('emergency-btn')?.addEventListener('click', () => {
            this.emergency.sendEmergencyAlert();
        });

        // Network status changes
        window.addEventListener('online', () => {
            this.updateConnectionStatus(true);
        });

        window.addEventListener('offline', () => {
            this.updateConnectionStatus(false);
        });

        // Keyboard shortcuts
        document.addEventListener('keydown', (e) => {
            if (e.ctrlKey || e.metaKey) {
                switch (e.key) {
                    case 'Enter':
                        e.preventDefault();
                        this.sendMessage();
                        break;
                    case 'm':
                        e.preventDefault();
                        document.getElementById('message-input')?.focus();
                        break;
                    case 'e':
                        e.preventDefault();
                        this.emergency.sendEmergencyAlert();
                        break;
                }
            }
        });

        // Auto-save and restore
        this.autoSaveState();
        this.restoreState();
    }

    startRealTimeUpdates() {
        // Network metrics update
        setInterval(() => {
            this.updateNetworkMetrics();
        }, 2000);

        // P2P message updates
        setInterval(() => {
            this.p2p.checkForMessages();
        }, 1000);

        // Storage availability updates
        setInterval(() => {
            this.storage.updateAvailability();
        }, 5000);

        // Emergency status check
        setInterval(() => {
            this.emergency.checkNetworkStatus();
        }, 3000);

        // Analytics update
        setInterval(() => {
            this.updateAnalytics();
        }, 10000);
    }

    async loadDemoData() {
        // Simulate initial network state
        await this.network.loadDemoNetwork();
        
        // Load demo apps
        await this.loadDemoApps();
        
        // Load demo files
        await this.storage.loadDemoFiles();
        
        // Initialize metrics
        this.updateNetworkMetrics();
        this.updateAnalytics();
    }

    async loadDemoApps() {
        const apps = [
            {
                id: 'mesh-chat',
                name: 'MeshChat',
                description: 'Decentralized messaging without servers',
                icon: '💬',
                category: 'Communication',
                status: 'active',
                users: 1247
            },
            {
                id: 'p2p-files',
                name: 'P2P Files',
                description: 'Share files directly between devices',
                icon: '📁',
                category: 'Storage',
                status: 'active',
                users: 856
            },
            {
                id: 'edge-vision',
                name: 'EdgeVision',
                description: 'AI-powered image recognition on-device',
                icon: '👁️',
                category: 'AI',
                status: 'active',
                users: 432
            },
            {
                id: 'mesh-social',
                name: 'MeshSocial',
                description: 'Social network that works offline',
                icon: '🌐',
                category: 'Social',
                status: 'active',
                users: 2103
            },
            {
                id: 'emergency-link',
                name: 'EmergencyLink',
                description: 'Communication during disasters',
                icon: '🚨',
                category: 'Emergency',
                status: 'active',
                users: 789
            },
            {
                id: 'mesh-gaming',
                name: 'MeshGaming',
                description: 'Multiplayer gaming without servers',
                icon: '🎮',
                category: 'Gaming',
                status: 'active',
                users: 567
            }
        ];

        const appsGrid = document.getElementById('apps-grid');
        if (appsGrid) {
            appsGrid.innerHTML = '';
            apps.forEach(app => {
                const appElement = this.createAppElement(app);
                appsGrid.appendChild(appElement);
            });
        }
    }

    createAppElement(app) {
        const element = document.createElement('div');
        element.className = 'card';
        element.innerHTML = `
            <div class="flex items-center gap-md mb-md">
                <div style="font-size: 24px;">${app.icon}</div>
                <div>
                    <h3 class="mb-xs">${app.name}</h3>
                    <p class="text-secondary" style="font-size: var(--text-small);">${app.users.toLocaleString()} users</p>
                </div>
            </div>
            <p class="mb-md" style="font-size: var(--text-small);">${app.description}</p>
            <div class="flex items-center justify-between">
                <span class="status-indicator ${app.status === 'active' ? 'online' : 'offline'}"></span>
                <button class="btn btn-primary" onclick="appInstance.openApp('${app.id}')">
                    Launch
                </button>
            </div>
        `;
        return element;
    }

    openApp(appId) {
        console.log(`🚀 Opening app: ${appId}`);
        
        // In a real implementation, this would load the actual app
        switch (appId) {
            case 'mesh-chat':
                this.p2p.openChat();
                break;
            case 'p2p-files':
                this.storage.showFileManager();
                break;
            case 'edge-vision':
                this.ai.openVisionDemo();
                break;
            default:
                this.showNotification(`Opening ${appId}...`, 'info');
        }
    }

    sendMessage() {
        const input = document.getElementById('message-input');
        const message = input?.value?.trim();
        
        if (!message) {
            this.showNotification('Please enter a message', 'warning');
            return;
        }

        this.p2p.sendMessage(message);
        input.value = '';
        this.metrics.messageCount++;
    }

    runAIQuery() {
        const input = document.getElementById('ai-query');
        const query = input?.value?.trim();
        
        if (!query) {
            this.showNotification('Please enter a query', 'warning');
            return;
        }

        this.ai.processQuery(query);
        input.value = '';
    }

    updateNetworkMetrics() {
        const metrics = this.network.getMetrics();
        
        // Update dashboard metrics
        this.updateElement('online-nodes', metrics.onlineNodes.toString());
        this.updateElement('total-bandwidth', `${(metrics.totalBandwidth / 1000).toFixed(1)} Gbps`);
        this.updateElement('network-uptime', `${metrics.uptime.toFixed(1)}%`);
    }

    updateAnalytics() {
        // Update latency chart
        const latencyData = this.network.getLatencyData();
        this.updateChart('latency-chart', latencyData, 'latency');
        
        // Update health chart
        const healthData = this.network.getHealthData();
        this.updateChart('health-chart', healthData, 'health');
        
        // Update bandwidth chart
        const bandwidthData = this.getBandwidthData();
        this.updateChart('bandwidth-chart', bandwidthData, 'bandwidth');
    }

    updateChart(canvasId, data, type) {
        const canvas = document.getElementById(canvasId);
        if (!canvas) return;
        
        const ctx = canvas.getContext('2d');
        const width = canvas.width;
        const height = canvas.height;
        
        // Clear canvas
        ctx.clearRect(0, 0, width, height);
        
        // Draw simple bar chart
        const barWidth = width / data.length;
        data.forEach((value, index) => {
            const barHeight = (value / Math.max(...data)) * height * 0.8;
            const x = index * barWidth;
            const y = height - barHeight;
            
            ctx.fillStyle = type === 'latency' ? 'var(--semantic-error)' :
                           type === 'health' ? 'var(--semantic-success)' :
                           'var(--accent)';
            ctx.fillRect(x, y, barWidth - 2, barHeight);
        });
    }

    getBandwidthData() {
        // Generate simulated bandwidth usage data
        return Array.from({length: 20}, () => Math.random() * 1000);
    }

    updateConnectionStatus(isOnline) {
        const status = document.getElementById('connection-status');
        if (!status) return;
        
        const indicator = status.querySelector('.status-indicator');
        const text = status.querySelector('.text-data');
        
        if (isOnline) {
            indicator.className = 'status-indicator online';
            text.textContent = 'Connected';
        } else {
            indicator.className = 'status-indicator offline';
            text.textContent = 'Offline';
        }
    }

    showIdentityDialog() {
        const identity = {
            did: `did:cloudless:${this.deviceId}`,
            name: 'Device Node',
            status: 'Active',
            uptime: this.formatUptime(Date.now() - this.metrics.startTime)
        };
        
        this.showModal('Identity', `
            <div class="text-center">
                <div style="font-size: 48px; margin-bottom: var(--space-md);">👤</div>
                <h3>${identity.name}</h3>
                <p class="text-data" style="margin: var(--space-sm) 0;">${identity.did}</p>
                <p class="text-secondary">${identity.status}</p>
                <p class="text-secondary">Uptime: ${identity.uptime}</p>
                <div class="mt-md">
                    <button class="btn btn-primary" onclick="appInstance.generateNewIdentity()">
                        Generate New Identity
                    </button>
                </div>
            </div>
        `);
    }

    showSettingsDialog() {
        this.showModal('Settings', `
            <div class="flex flex-col gap-md">
                <div class="card">
                    <h4 class="mb-sm">Network Configuration</h4>
                    <label class="flex items-center gap-sm mb-sm">
                        <input type="checkbox" id="mesh-routing" checked />
                        Enable Mesh Routing
                    </label>
                    <label class="flex items-center gap-sm mb-sm">
                        <input type="checkbox" id="satellite-mode" checked />
                        Satellite Connectivity
                    </label>
                    <label class="flex items-center gap-sm">
                        <input type="checkbox" id="emergency-mode" checked />
                        Emergency Mode
                    </label>
                </div>
                <div class="card">
                    <h4 class="mb-sm">Privacy & Security</h4>
                    <label class="flex items-center gap-sm mb-sm">
                        <input type="checkbox" id="e2e-encryption" checked />
                        End-to-End Encryption
                    </label>
                    <label class="flex items-center gap-sm mb-sm">
                        <input type="checkbox" id="zero-knowledge" checked />
                        Zero-Knowledge Identity
                    </label>
                    <label class="flex items-center gap-sm">
                        <input type="checkbox" id="anonymous-mode" />
                        Anonymous Mode
                    </label>
                </div>
            </div>
        `);
    }

    showModal(title, content) {
        const modal = document.createElement('div');
        modal.style.cssText = `
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: rgba(0, 0, 0, 0.8);
            display: flex;
            align-items: center;
            justify-content: center;
            z-index: 1000;
        `;
        
        modal.innerHTML = `
            <div class="card" style="max-width: 500px; max-height: 80vh; overflow-y: auto;">
                <div class="flex items-center justify-between mb-md">
                    <h2>${title}</h2>
                    <button class="btn" onclick="this.closest('[style*=position: fixed]').remove()">✕</button>
                </div>
                ${content}
            </div>
        `;
        
        document.body.appendChild(modal);
    }

    showNotification(message, type = 'info') {
        const notification = document.createElement('div');
        notification.style.cssText = `
            position: fixed;
            top: var(--space-xl);
            right: var(--space-xl);
            background: var(--bg-surface-1);
            border: 1px solid var(--border-subtle);
            border-radius: var(--radius-md);
            padding: var(--space-md);
            max-width: 300px;
            z-index: 1000;
            animation: slideIn 0.3s ease-out;
        `;
        
        const colors = {
            info: 'var(--accent)',
            success: 'var(--semantic-success)',
            warning: 'var(--semantic-warning)',
            error: 'var(--semantic-error)'
        };
        
        notification.style.borderColor = colors[type] || colors.info;
        notification.innerHTML = `
            <div class="flex items-center gap-sm">
                <span style="color: ${colors[type] || colors.info};">●</span>
                <span>${message}</span>
            </div>
        `;
        
        document.body.appendChild(notification);
        
        setTimeout(() => {
            notification.remove();
        }, 5000);
    }

    updateElement(id, value) {
        const element = document.getElementById(id);
        if (element) {
            element.textContent = value;
        }
    }

    generateDeviceId() {
        return 'device_' + Math.random().toString(36).substr(2, 16);
    }

    formatUptime(milliseconds) {
        const seconds = Math.floor(milliseconds / 1000);
        const minutes = Math.floor(seconds / 60);
        const hours = Math.floor(minutes / 60);
        
        if (hours > 0) {
            return `${hours}h ${minutes % 60}m`;
        } else if (minutes > 0) {
            return `${minutes}m ${seconds % 60}s`;
        } else {
            return `${seconds}s`;
        }
    }

    // State management
    autoSaveState() {
        setInterval(() => {
            const state = {
                deviceId: this.deviceId,
                metrics: this.metrics,
                timestamp: Date.now()
            };
            localStorage.setItem('cloudless-state', JSON.stringify(state));
        }, 30000); // Save every 30 seconds
    }

    restoreState() {
        try {
            const saved = localStorage.getItem('cloudless-state');
            if (saved) {
                const state = JSON.parse(saved);
                if (Date.now() - state.timestamp < 3600000) { // 1 hour
                    this.deviceId = state.deviceId;
                    this.metrics = {...this.metrics, ...state.metrics};
                }
            }
        } catch (error) {
            console.warn('Failed to restore state:', error);
        }
    }

    // Event system
    emit(event, data) {
        document.dispatchEvent(new CustomEvent(`cloudless:${event}`, { detail: data }));
    }

    on(event, callback) {
        document.addEventListener(`cloudless:${event}`, callback);
    }

    showError(message) {
        this.showNotification(message, 'error');
    }
}

// Initialize application
let appInstance;
document.addEventListener('DOMContentLoaded', () => {
    appInstance = new CloudlessInternetApp();
});

// Service Worker registration for PWA
if ('serviceWorker' in navigator) {
    window.addEventListener('load', () => {
        navigator.serviceWorker.register('/sw.js')
            .then(registration => {
                console.log('SW registered: ', registration);
            })
            .catch(registrationError => {
                console.log('SW registration failed: ', registrationError);
            });
    });
}