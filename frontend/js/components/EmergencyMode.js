// Cloudless Internet - Emergency Mode Component
// Network resilience and disaster recovery

class EmergencyMode {
    constructor() {
        this.emergencyState = 'normal'; // 'normal', 'emergency', 'disaster'
        this.activeAlerts = new Map();
        this.emergencyContacts = new Set();
        this.backupNodes = [];
        this.satelliteNodes = [];
        this.disasterProtocols = new Map();
        
        // Network resilience metrics
        this.networkHealth = {
            connectivity: 100,
            redundancy: 85,
            bandwidth: 90,
            latency: 95,
            uptime: 99.9
        };
        
        // Emergency mode settings
        this.settings = {
            autoBackup: true,
            satelliteMode: false,
            bandwidthLimit: 100, // Mbps
            priorityLevel: 'normal', // 'normal', 'emergency', 'critical'
            dataRetention: 7 * 24 * 60 * 60 * 1000, // 7 days
            alertThreshold: 80 // Network health threshold for alerts
        };
        
        this.initialize();
    }

    async initialize() {
        console.log('🚨 Initializing Emergency Mode...');
        
        // Load emergency protocols
        await this.loadEmergencyProtocols();
        
        // Setup satellite connectivity
        await this.initializeSatelliteMode();
        
        // Initialize backup systems
        await this.initializeBackupSystems();
        
        // Start monitoring
        this.startEmergencyMonitoring();
        
        console.log('✅ Emergency Mode initialized');
    }

    async loadEmergencyProtocols() {
        const protocols = [
            {
                id: 'natural-disaster',
                name: 'Natural Disaster Response',
                description: 'Protocols for earthquakes, floods, hurricanes',
                triggers: ['seismic-activity', 'weather-alert', 'flood-warning'],
                actions: [
                    'activate-emergency-nodes',
                    'enable-satellite-backup',
                    'prioritize-life-safety-traffic',
                    'alert-emergency-services'
                ],
                priority: 'critical'
            },
            {
                id: 'network-outage',
                name: 'Network Outage Response',
                description: '应对网络中断的协议',
                triggers: ['connectivity-loss', 'bandwidth-degradation', 'node-failure'],
                actions: [
                    'activate-mesh-routing',
                    'enable-offline-mode',
                    'backup-data-synchronization',
                    'reconnect-attempts'
                ],
                priority: 'high'
            },
            {
                id: 'security-threat',
                name: 'Security Threat Response',
                description: '应对安全威胁的协议',
                triggers: ['intrusion-detection', 'ddos-attack', 'malware-spread'],
                actions: [
                    'isolate-compromised-nodes',
                    'activate-security-protocols',
                    'notify-authorities',
                    'secure-communications'
                ],
                priority: 'critical'
            },
            {
                id: 'medical-emergency',
                name: 'Medical Emergency Response',
                description: '医疗急救通讯协议',
                triggers: ['medical-alert', 'ambulance-request', 'hospital-connection'],
                actions: [
                    'prioritize-medical-traffic',
                    'connect-emergency-services',
                    'location-sharing-enabled',
                    'vital-signs-monitoring'
                ],
                priority: 'critical'
            }
        ];
        
        protocols.forEach(protocol => {
            this.disasterProtocols.set(protocol.id, protocol);
        });
        
        console.log(`📋 Loaded ${protocols.length} emergency protocols`);
    }

    async initializeSatelliteMode() {
        // Simulate satellite constellation data
        this.satelliteNodes = [
            {
                id: 'leo-001',
                name: 'LEO Satellite Alpha',
                type: 'leo',
                altitude: 550, // km
                inclination: 53,
                longitude: -100,
                coverage: {
                    north: 70,
                    south: -70,
                    east: 180,
                    west: -180
                },
                bandwidth: 1000, // Mbps
                latency: 45, // ms
                status: 'operational',
                lastContact: new Date(),
                capacity: 75 // percentage
            },
            {
                id: 'leo-002',
                name: 'LEO Satellite Beta',
                type: 'leo',
                altitude: 550,
                inclination: 53,
                longitude: -80,
                coverage: {
                    north: 70,
                    south: -70,
                    east: 180,
                    west: -180
                },
                bandwidth: 1000,
                latency: 50,
                status: 'operational',
                lastContact: new Date(),
                capacity: 60
            },
            {
                id: 'leo-003',
                name: 'LEO Satellite Gamma',
                type: 'leo',
                altitude: 550,
                inclination: 53,
                longitude: -60,
                coverage: {
                    north: 70,
                    south: -70,
                    east: 180,
                    west: -180
                },
                bandwidth: 1000,
                latency: 48,
                status: 'maintenance',
                lastContact: new Date(Date.now() - 300000), // 5 minutes ago
                capacity: 0
            }
        ];
        
        console.log(`🛰️ Initialized ${this.satelliteNodes.length} satellite nodes`);
    }

    async initializeBackupSystems() {
        // Initialize backup node detection
        this.backupNodes = [
            {
                id: 'backup-001',
                type: 'mesh-relay',
                location: { lat: 40.7128, lng: -74.0060 }, // NYC
                capacity: 80,
                status: 'standby',
                lastActive: new Date(Date.now() - 3600000) // 1 hour ago
            },
            {
                id: 'backup-002',
                type: 'edge-server',
                location: { lat: 34.0522, lng: -118.2437 }, // LA
                capacity: 90,
                status: 'standby',
                lastActive: new Date(Date.now() - 1800000) // 30 minutes ago
            },
            {
                id: 'backup-003',
                type: 'mobile-node',
                location: { lat: 51.5074, lng: -0.1278 }, // London
                capacity: 60,
                status: 'active',
                lastActive: new Date()
            }
        ];
        
        console.log(`💾 Initialized ${this.backupNodes.length} backup systems`);
    }

    startEmergencyMonitoring() {
        // Monitor network health continuously
        setInterval(() => {
            this.monitorNetworkHealth();
        }, 3000);
        
        // Check emergency protocols
        setInterval(() => {
            this.checkEmergencyTriggers();
        }, 5000);
        
        // Update satellite status
        setInterval(() => {
            this.updateSatelliteStatus();
        }, 10000);
        
        // Backup data synchronization
        setInterval(() => {
            if (this.settings.autoBackup) {
                this.performDataBackup();
            }
        }, 60000); // Every minute
    }

    monitorNetworkHealth() {
        // Simulate network health monitoring
        const changes = {
            connectivity: (Math.random() - 0.5) * 2, // ±1%
            redundancy: (Math.random() - 0.5) * 4, // ±2%
            bandwidth: (Math.random() - 0.5) * 6, // ±3%
            latency: (Math.random() - 0.5) * 4, // ±2%
            uptime: (Math.random() - 0.5) * 0.2 // ±0.1%
        };
        
        // Apply changes with constraints
        Object.keys(this.networkHealth).forEach(metric => {
            const current = this.networkHealth[metric];
            const change = changes[metric] || 0;
            this.networkHealth[metric] = Math.max(0, Math.min(100, current + change));
        });
        
        // Check if any metric falls below threshold
        const lowMetrics = Object.entries(this.networkHealth)
            .filter(([_, value]) => value < this.settings.alertThreshold)
            .map(([key, _]) => key);
        
        if (lowMetrics.length > 0) {
            this.handleNetworkDegradation(lowMetrics);
        }
    }

    handleNetworkDegradation(degradedMetrics) {
        console.warn('⚠️ Network degradation detected:', degradedMetrics);
        
        // Automatically switch to emergency protocols if severe
        const severeDegradation = degradedMetrics.filter(metric => 
            this.networkHealth[metric] < 50
        );
        
        if (severeDegradation.length > 0) {
            this.activateEmergencyMode('network-outage', {
                degradedMetrics,
                severity: 'high'
            });
        }
    }

    checkEmergencyTriggers() {
        // Simulate checking for emergency triggers
        const triggerTypes = [
            { type: 'seismic-activity', probability: 0.05 },
            { type: 'weather-alert', probability: 0.1 },
            { type: 'connectivity-loss', probability: 0.02 },
            { type: 'bandwidth-degradation', probability: 0.03 },
            { type: 'intrusion-detection', probability: 0.01 },
            { type: 'medical-alert', probability: 0.02 }
        ];
        
        for (const trigger of triggerTypes) {
            if (Math.random() < trigger.probability) {
                this.handleEmergencyTrigger(trigger.type);
            }
        }
    }

    handleEmergencyTrigger(triggerType) {
        console.log(`🚨 Emergency trigger detected: ${triggerType}`);
        
        // Find appropriate protocol
        const protocol = this.findProtocolByTrigger(triggerType);
        if (protocol) {
            this.activateEmergencyProtocol(protocol.id, triggerType);
        }
    }

    findProtocolByTrigger(triggerType) {
        for (const protocol of this.disasterProtocols.values()) {
            if (protocol.triggers.includes(triggerType)) {
                return protocol;
            }
        }
        return null;
    }

    async activateEmergencyProtocol(protocolId, triggerType) {
        const protocol = this.disasterProtocols.get(protocolId);
        if (!protocol) return;
        
        console.log(`🚨 Activating emergency protocol: ${protocol.name}`);
        
        try {
            // Execute protocol actions
            for (const action of protocol.actions) {
                await this.executeProtocolAction(action, triggerType);
            }
            
            // Create emergency alert
            const alert = await this.createEmergencyAlert(protocol, triggerType);
            
            // Update emergency state
            this.emergencyState = 'emergency';
            this.settings.priorityLevel = protocol.priority;
            
            // Emit events
            document.dispatchEvent(new CustomEvent('emergency:protocol-activated', {
                detail: { protocol, triggerType, alert }
            }));
            
            console.log(`✅ Emergency protocol activated: ${protocol.name}`);
            
        } catch (error) {
            console.error(`Failed to activate protocol ${protocolId}:`, error);
        }
    }

    async executeProtocolAction(action, triggerType) {
        console.log(`⚡ Executing action: ${action}`);
        
        switch (action) {
            case 'activate-emergency-nodes':
                await this.activateEmergencyNodes();
                break;
            case 'enable-satellite-backup':
                await this.enableSatelliteBackup();
                break;
            case 'prioritize-life-safety-traffic':
                await this.prioritizeLifeSafetyTraffic();
                break;
            case 'alert-emergency-services':
                await this.alertEmergencyServices(triggerType);
                break;
            case 'activate-mesh-routing':
                await this.activateMeshRouting();
                break;
            case 'enable-offline-mode':
                await this.enableOfflineMode();
                break;
            case 'backup-data-synchronization':
                await this.emergencyDataBackup();
                break;
            case 'reconnect-attempts':
                await this.attemptNetworkReconnection();
                break;
            case 'isolate-compromised-nodes':
                await this.isolateCompromisedNodes();
                break;
            case 'activate-security-protocols':
                await this.activateSecurityProtocols();
                break;
            case 'notify-authorities':
                await this.notifyAuthorities(triggerType);
                break;
            case 'secure-communications':
                await this.secureCommunications();
                break;
            case 'connect-emergency-services':
                await this.connectEmergencyServices();
                break;
            case 'location-sharing-enabled':
                await this.enableLocationSharing();
                break;
            case 'vital-signs-monitoring':
                await this.enableVitalSignsMonitoring();
                break;
            default:
                console.warn(`Unknown action: ${action}`);
        }
    }

    async activateEmergencyNodes() {
        // Activate standby backup nodes
        const standbyNodes = this.backupNodes.filter(node => node.status === 'standby');
        
        for (const node of standbyNodes) {
            node.status = 'active';
            node.lastActive = new Date();
            console.log(`📡 Activated backup node: ${node.id}`);
        }
    }

    async enableSatelliteBackup() {
        // Switch to satellite-only mode
        this.settings.satelliteMode = true;
        this.settings.bandwidthLimit = 50; // Reduced bandwidth
        
        const operationalSatellites = this.satelliteNodes.filter(sat => sat.status === 'operational');
        console.log(`🛰️ Enabled satellite backup: ${operationalSatellites.length} satellites available`);
    }

    async prioritizeLifeSafetyTraffic() {
        // Set high priority for emergency communications
        this.settings.priorityLevel = 'critical';
        this.settings.bandwidthLimit = 20; // Reserve bandwidth for emergency
        
        console.log('🚨 Life safety traffic prioritized');
    }

    async alertEmergencyServices(triggerType) {
        // Send alerts to emergency services
        const alert = {
            id: `alert_${Date.now()}`,
            type: triggerType,
            timestamp: new Date(),
            location: 'Unknown', // Would use actual location
            priority: 'critical',
            message: `Emergency detected: ${triggerType}`
        };
        
        console.log('🚨 Emergency services alerted:', alert);
        
        // In real implementation, would actually send to emergency services
    }

    async activateMeshRouting() {
        // Activate mesh routing protocols
        this.networkHealth.redundancy = Math.min(100, this.networkHealth.redundancy + 20);
        
        console.log('🕸️ Mesh routing activated');
    }

    async enableOfflineMode() {
        // Enable offline-first capabilities
        this.emergencyState = 'disaster';
        
        console.log('📱 Offline mode enabled');
    }

    async emergencyDataBackup() {
        // Perform emergency data backup
        console.log('💾 Performing emergency data backup...');
        
        try {
            const backup = await this.createEmergencyBackup();
            console.log('✅ Emergency backup completed:', backup.id);
        } catch (error) {
            console.error('Emergency backup failed:', error);
        }
    }

    async attemptNetworkReconnection() {
        // Attempt to reconnect to network
        console.log('🔄 Attempting network reconnection...');
        
        // Simulate reconnection attempts
        for (let i = 0; i < 3; i++) {
            await new Promise(resolve => setTimeout(resolve, 5000)); // Wait 5 seconds
            
            if (Math.random() < 0.7) { // 70% success rate
                console.log('✅ Network reconnection successful');
                this.emergencyState = 'normal';
                return;
            }
        }
        
        console.log('❌ Network reconnection failed');
    }

    async isolateCompromisedNodes() {
        // Isolate potentially compromised nodes
        console.log('🔒 Isolating compromised nodes...');
        
        // Simulate node isolation
        this.networkHealth.connectivity = Math.max(0, this.networkHealth.connectivity - 10);
    }

    async activateSecurityProtocols() {
        // Activate enhanced security measures
        console.log('🛡️ Security protocols activated');
        
        // Would implement actual security measures
    }

    async notifyAuthorities(triggerType) {
        // Notify relevant authorities
        console.log(`📞 Notifying authorities about: ${triggerType}`);
    }

    async secureCommunications() {
        // Enable secure communication protocols
        console.log('🔐 Securing all communications');
    }

    async connectEmergencyServices() {
        // Connect to emergency services network
        console.log('🚑 Connecting to emergency services');
    }

    async enableLocationSharing() {
        // Enable location sharing for emergency response
        console.log('📍 Location sharing enabled for emergency services');
    }

    async enableVitalSignsMonitoring() {
        // Enable vital signs monitoring (for medical emergencies)
        console.log('💓 Vital signs monitoring enabled');
    }

    async createEmergencyAlert(protocol, triggerType) {
        const alert = {
            id: `emergency_${Date.now()}`,
            type: protocol.id,
            severity: protocol.priority,
            message: `Emergency protocol ${protocol.name} activated due to ${triggerType}`,
            location: { lat: 0, lng: 0 }, // Would use actual location
            affectedNodes: this.getAffectedNodes(),
            issuedBy: 'system',
            issuedAt: new Date(),
            expiresAt: new Date(Date.now() + 24 * 60 * 60 * 1000), // 24 hours
            acknowledgments: []
        };
        
        this.activeAlerts.set(alert.id, alert);
        
        return alert;
    }

    getAffectedNodes() {
        // Return list of nodes affected by the emergency
        return Array.from(this.backupNodes.keys()).slice(0, 3);
    }

    updateSatelliteStatus() {
        // Update satellite node statuses
        this.satelliteNodes.forEach(satellite => {
            // Simulate satellite status changes
            const statusChange = Math.random();
            
            if (statusChange < 0.01) { // 1% chance of status change
                const statuses = ['operational', 'maintenance', 'offline'];
                const currentIndex = statuses.indexOf(satellite.status);
                const newIndex = (currentIndex + 1) % statuses.length;
                satellite.status = statuses[newIndex];
                
                console.log(`🛰️ Satellite ${satellite.name} status changed to: ${satellite.status}`);
            }
            
            satellite.lastContact = new Date();
        });
    }

    async performDataBackup() {
        // Perform regular data backup
        try {
            const backup = await this.createBackup();
            console.log('💾 Data backup completed:', backup.id);
        } catch (error) {
            console.warn('Data backup failed:', error);
        }
    }

    async createEmergencyBackup() {
        const backup = {
            id: `emergency_backup_${Date.now()}`,
            timestamp: new Date(),
            type: 'emergency',
            data: {
                networkState: this.networkHealth,
                activeAlerts: Array.from(this.activeAlerts.values()),
                backupNodes: this.backupNodes,
                settings: this.settings
            },
            size: JSON.stringify({
                networkState: this.networkHealth,
                activeAlerts: Array.from(this.activeAlerts.values())
            }).length
        };
        
        // Store backup locally
        localStorage.setItem(`emergency_backup_${backup.id}`, JSON.stringify(backup));
        
        return backup;
    }

    async createBackup() {
        const backup = {
            id: `backup_${Date.now()}`,
            timestamp: new Date(),
            type: 'regular',
            data: {
                networkHealth: this.networkHealth,
                activeAlerts: Array.from(this.activeAlerts.values()),
                emergencyState: this.emergencyState
            }
        };
        
        localStorage.setItem(`regular_backup_${backup.id}`, JSON.stringify(backup));
        
        return backup;
    }

    // Public API methods
    async toggleDisasterMode() {
        if (this.emergencyState === 'normal') {
            await this.activateEmergencyMode('manual', { triggeredBy: 'user' });
        } else {
            await this.deactivateEmergencyMode();
        }
    }

    async toggleSatelliteMode() {
        if (!this.settings.satelliteMode) {
            await this.enableSatelliteBackup();
            this.showNotification('Satellite mode enabled', 'info');
        } else {
            this.settings.satelliteMode = false;
            this.settings.bandwidthLimit = 100;
            this.showNotification('Satellite mode disabled', 'info');
        }
    }

    async activateEmergencyMode(reason, data = {}) {
        console.log('🚨 Activating emergency mode:', reason);
        
        this.emergencyState = 'emergency';
        this.settings.priorityLevel = 'high';
        
        // Create emergency alert
        const alert = {
            id: `emergency_${Date.now()}`,
            type: 'manual-activation',
            severity: 'high',
            message: `Emergency mode activated: ${reason}`,
            location: { lat: 0, lng: 0 },
            affectedNodes: [],
            issuedBy: 'user',
            issuedAt: new Date(),
            expiresAt: new Date(Date.now() + 3600000), // 1 hour
            acknowledgments: []
        };
        
        this.activeAlerts.set(alert.id, alert);
        
        this.updateEmergencyStatus();
        this.showNotification('Emergency mode activated', 'warning');
    }

    async deactivateEmergencyMode() {
        console.log('✅ Deactivating emergency mode');
        
        this.emergencyState = 'normal';
        this.settings.priorityLevel = 'normal';
        this.settings.satelliteMode = false;
        this.settings.bandwidthLimit = 100;
        
        this.updateEmergencyStatus();
        this.showNotification('Emergency mode deactivated', 'success');
    }

    async sendEmergencyAlert() {
        // Create emergency alert dialog
        const alertTypes = [
            { value: 'medical', label: 'Medical Emergency', icon: '🚑' },
            { value: 'fire', label: 'Fire Emergency', icon: '🔥' },
            { value: 'crime', label: 'Security Threat', icon: '🚨' },
            { value: 'natural', label: 'Natural Disaster', icon: '🌪️' },
            { value: 'other', label: 'Other Emergency', icon: '⚠️' }
        ];
        
        const typeOptions = alertTypes.map(type => 
            `${type.icon} ${type.label}`
        ).join('\n');
        
        const selection = prompt(`Select emergency type:\n${typeOptions}\n\nEnter number (1-${alertTypes.length}):`);
        
        const typeIndex = parseInt(selection) - 1;
        if (typeIndex >= 0 && typeIndex < alertTypes.length) {
            const selectedType = alertTypes[typeIndex];
            
            const message = prompt('Enter emergency details:');
            
            if (message) {
                await this.sendEmergencyAlert(selectedType, message);
            }
        }
    }

    async sendEmergencyAlert(type, message) {
        const alert = {
            id: `user_emergency_${Date.now()}`,
            type: type.value,
            severity: 'critical',
            message: message,
            location: await this.getCurrentLocation(),
            affectedNodes: [],
            issuedBy: 'user',
            issuedAt: new Date(),
            expiresAt: new Date(Date.now() + 1800000), // 30 minutes
            acknowledgments: []
        };
        
        this.activeAlerts.set(alert.id, alert);
        
        console.log('🚨 User emergency alert sent:', alert);
        
        this.showNotification(`${type.icon} Emergency alert sent!`, 'warning');
        
        // Emit emergency alert event
        document.dispatchEvent(new CustomEvent('emergency:user-alert', {
            detail: alert
        }));
    }

    async getCurrentLocation() {
        try {
            return new Promise((resolve) => {
                if ('geolocation' in navigator) {
                    navigator.geolocation.getCurrentPosition(
                        (position) => {
                            resolve({
                                lat: position.coords.latitude,
                                lng: position.coords.longitude,
                                accuracy: position.coords.accuracy
                            });
                        },
                        () => {
                            resolve({ lat: 0, lng: 0, accuracy: -1 });
                        },
                        { timeout: 5000 }
                    );
                } else {
                    resolve({ lat: 0, lng: 0, accuracy: -1 });
                }
            });
        } catch (error) {
            console.warn('Location access failed:', error);
            return { lat: 0, lng: 0, accuracy: -1 };
        }
    }

    updateEmergencyStatus() {
        const emergencyStatus = document.getElementById('emergency-status');
        if (!emergencyStatus) return;
        
        let statusText, statusClass, icon;
        
        switch (this.emergencyState) {
            case 'emergency':
                statusText = 'Emergency Mode Active';
                statusClass = 'warning pulse';
                icon = '🚨';
                break;
            case 'disaster':
                statusText = 'Disaster Recovery';
                statusClass = 'error';
                icon = '🆘';
                break;
            default:
                statusText = 'Network Stable';
                statusClass = 'online';
                icon = '✅';
        }
        
        emergencyStatus.innerHTML = `
            <div class="flex items-center gap-sm">
                <span class="status-indicator ${statusClass}"></span>
                <span>${icon} ${statusText}</span>
                ${this.settings.satelliteMode ? '<span class="text-secondary">(Satellite)</span>' : ''}
            </div>
        `;
    }

    checkNetworkStatus() {
        // Update network status display
        this.updateEmergencyStatus();
        
        // Check if we should exit emergency mode
        if (this.emergencyState === 'emergency') {
            const healthScore = Object.values(this.networkHealth)
                .reduce((sum, value) => sum + value, 0) / Object.keys(this.networkHealth).length;
            
            if (healthScore > 90) {
                console.log('Network recovered, deactivating emergency mode');
                setTimeout(() => this.deactivateEmergencyMode(), 5000);
            }
        }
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

    getEmergencyStats() {
        return {
            state: this.emergencyState,
            priorityLevel: this.settings.priorityLevel,
            activeAlerts: this.activeAlerts.size,
            satelliteMode: this.settings.satelliteMode,
            networkHealth: this.networkHealth,
            backupNodes: this.backupNodes.length,
            satelliteNodes: this.satelliteNodes.length
        };
    }

    // Cleanup
    destroy() {
        // Save state before cleanup
        this.performDataBackup();
        
        // Clear monitoring intervals would be done in real implementation
        this.activeAlerts.clear();
        this.emergencyContacts.clear();
    }
}