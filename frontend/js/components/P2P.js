// Cloudless Internet - P2P Messaging Component
// Decentralized messaging without central servers

class P2PMessaging {
    constructor() {
        this.messages = [];
        this.peers = new Map();
        this.messageQueue = [];
        this.encryption = new WebCryptoAPI();
        this.keyPair = null;
        this.identity = null;
        this.isConnected = false;
        this.connectionQuality = 'good'; // 'good', 'fair', 'poor', 'offline'
        
        // Message processing
        this.processingInterval = null;
        this.retryAttempts = new Map();
        this.messageId = 0;
        
        // CRDT for conflict-free messaging
        this.crdt = new MessageCRDT();
        
        // WebRTC connections for direct peer communication
        this.rtcConnections = new Map();
        this.dataChannel = null;
        
        this.initialize();
    }

    async initialize() {
        console.log('💬 Initializing P2P Messaging...');
        
        // Generate encryption keys
        await this.generateKeys();
        
        // Create local identity
        await this.createIdentity();
        
        // Setup WebRTC connection
        await this.setupWebRTC();
        
        // Start message processing
        this.startMessageProcessing();
        
        // Setup event listeners
        this.setupEventListeners();
        
        this.isConnected = true;
        console.log('✅ P2P Messaging initialized');
    }

    async generateKeys() {
        try {
            // Generate RSA key pair for encryption
            const keyPair = await window.crypto.subtle.generateKey({
                name: 'RSA-OAEP',
                modulusLength: 2048,
                publicExponent: new Uint8Array([1, 0, 1]),
                hash: 'SHA-256'
            }, true, ['encrypt', 'decrypt']);
            
            this.keyPair = keyPair;
            
            // Generate symmetric key for message encryption
            this.symmetricKey = await window.crypto.subtle.generateKey({
                name: 'AES-GCM',
                length: 256
            }, true, ['encrypt', 'decrypt']);
            
            console.log('🔐 Generated encryption keys');
        } catch (error) {
            console.error('Failed to generate keys:', error);
            // Fallback to basic encryption
            this.symmetricKey = await this.encryption.generateAESKey();
        }
    }

    async createIdentity() {
        this.identity = {
            did: `did:cloudless:${this.generateDID()}`,
            publicKey: await this.exportPublicKey(),
            encryptedPrivateKey: await this.encryptPrivateKey(),
            profile: {
                name: `Node_${this.generateShortId()}`,
                avatar: this.generateAvatar(),
                bio: 'Decentralized node in the Cloudless Internet',
                status: 'online'
            },
            connections: [],
            reputation: 100,
            lastUpdated: new Date()
        };
        
        // Store identity locally
        localStorage.setItem('cloudless-identity', JSON.stringify(this.identity));
    }

    async exportPublicKey() {
        if (!this.keyPair?.publicKey) return null;
        
        const exported = await window.crypto.subtle.exportKey('spki', this.keyPair.publicKey);
        return this.arrayBufferToBase64(exported);
    }

    async encryptPrivateKey() {
        if (!this.keyPair?.privateKey) return null;
        
        const exported = await window.crypto.subtle.exportKey('pkcs8', this.keyPair.privateKey);
        const encrypted = await this.encryption.encryptAES(
            this.arrayBufferToBase64(exported),
            await this.deriveKeyFromPassword('cloudless-default')
        );
        
        return JSON.stringify(encrypted);
    }

    async deriveKeyFromPassword(password) {
        const encoder = new TextEncoder();
        const data = encoder.encode(password);
        const keyMaterial = await window.crypto.subtle.importKey(
            'raw',
            data,
            { name: 'PBKDF2' },
            false,
            ['deriveKey']
        );
        
        return await window.crypto.subtle.deriveKey(
            {
                name: 'PBKDF2',
                salt: encoder.encode('cloudless-salt'),
                iterations: 100000,
                hash: 'SHA-256'
            },
            keyMaterial,
            { name: 'AES-GCM', length: 256 },
            false,
            ['encrypt', 'decrypt']
        );
    }

    async setupWebRTC() {
        try {
            // Setup peer connection
            this.peerConnection = new RTCPeerConnection({
                iceServers: [
                    { urls: 'stun:stun.l.google.com:19302' },
                    { urls: 'stun:stun1.l.google.com:19302' }
                ]
            });
            
            // Create data channel for messaging
            this.dataChannel = this.peerConnection.createDataChannel('messages', {
                ordered: true
            });
            
            // Handle data channel events
            this.setupDataChannel();
            
            // Handle ICE candidates
            this.peerConnection.onicecandidate = (event) => {
                if (event.candidate) {
                    this.sendSignal('ice-candidate', event.candidate);
                }
            };
            
            // Handle connection state changes
            this.peerConnection.onconnectionstatechange = () => {
                this.updateConnectionState();
            };
            
            console.log('🔗 WebRTC connection established');
            
        } catch (error) {
            console.error('Failed to setup WebRTC:', error);
            // Fallback to local messaging
            this.setupLocalMessaging();
        }
    }

    setupDataChannel() {
        if (!this.dataChannel) return;
        
        this.dataChannel.onopen = () => {
            console.log('📡 Data channel opened');
            this.isConnected = true;
        };
        
        this.dataChannel.onmessage = (event) => {
            this.handleIncomingMessage(event.data);
        };
        
        this.dataChannel.onclose = () => {
            console.log('📡 Data channel closed');
            this.isConnected = false;
        };
        
        this.dataChannel.onerror = (error) => {
            console.error('Data channel error:', error);
        };
    }

    setupLocalMessaging() {
        // Fallback to local event-based messaging
        console.log('📡 Using local messaging fallback');
    }

    setupEventListeners() {
        // Listen for network topology changes
        document.addEventListener('network:node-selected', (event) => {
            this.handleNodeSelection(event.detail);
        });
        
        // Listen for app events
        document.addEventListener('cloudless:app:ready', () => {
            this.loadExistingMessages();
        });
        
        // Handle page visibility changes
        document.addEventListener('visibilitychange', () => {
            if (document.hidden) {
                this.pauseMessaging();
            } else {
                this.resumeMessaging();
            }
        });
        
        // Handle online/offline events
        window.addEventListener('online', () => {
            this.resumeMessaging();
        });
        
        window.addEventListener('offline', () => {
            this.pauseMessaging();
        });
    }

    startMessageProcessing() {
        this.processingInterval = setInterval(() => {
            this.processMessageQueue();
            this.cleanupOldMessages();
            this.syncWithPeers();
        }, 1000);
    }

    stopMessageProcessing() {
        if (this.processingInterval) {
            clearInterval(this.processingInterval);
            this.processingInterval = null;
        }
    }

    async sendMessage(content) {
        const message = {
            id: `msg_${Date.now()}_${this.messageId++}`,
            from: this.identity.did,
            to: 'broadcast', // Default to broadcast
            type: 'text',
            content: await this.encryptMessage(content),
            timestamp: new Date(),
            encrypted: true,
            crdt: await this.crdt.generateOperation({
                type: 'append',
                data: { content, timestamp: Date.now() }
            })
        };
        
        // Add to local messages
        this.messages.push(message);
        
        // Queue for network transmission
        this.messageQueue.push(message);
        
        // Update UI
        this.updateMessageList();
        
        console.log('📨 Message sent:', message.id);
    }

    async encryptMessage(content) {
        try {
            if (this.symmetricKey) {
                const encoded = new TextEncoder().encode(content);
                const encrypted = await window.crypto.subtle.encrypt(
                    { name: 'AES-GCM', iv: window.crypto.getRandomValues(new Uint8Array(12)) },
                    this.symmetricKey,
                    encoded
                );
                return this.arrayBufferToBase64(encrypted);
            } else {
                // Fallback to basic encryption
                return btoa(content); // Base64 encoding
            }
        } catch (error) {
            console.error('Encryption failed:', error);
            return content;
        }
    }

    async decryptMessage(encryptedContent) {
        try {
            if (this.symmetricKey) {
                const encrypted = this.base64ToArrayBuffer(encryptedContent);
                const decrypted = await window.crypto.subtle.decrypt(
                    { name: 'AES-GCM', iv: window.crypto.getRandomValues(new Uint8Array(12)) },
                    this.symmetricKey,
                    encrypted
                );
                return new TextDecoder().decode(decrypted);
            } else {
                // Fallback to basic decryption
                return atob(encryptedContent);
            }
        } catch (error) {
            console.error('Decryption failed:', error);
            return encryptedContent;
        }
    }

    handleIncomingMessage(data) {
        try {
            const message = JSON.parse(data);
            
            if (message.encrypted) {
                this.decryptMessage(message.content).then(decrypted => {
                    message.content = decrypted;
                    this.processMessage(message);
                });
            } else {
                this.processMessage(message);
            }
        } catch (error) {
            console.error('Failed to handle incoming message:', error);
        }
    }

    processMessage(message) {
        // Validate message
        if (!this.validateMessage(message)) {
            return;
        }
        
        // Check for conflicts using CRDT
        const conflicts = this.crdt.checkConflicts(message);
        if (conflicts.length > 0) {
            message.conflicts = conflicts;
        }
        
        // Merge with existing messages
        this.messages = this.crdt.mergeMessages(this.messages, message);
        
        // Update UI
        this.updateMessageList();
        
        console.log('📨 Message processed:', message.id);
    }

    validateMessage(message) {
        // Basic validation
        if (!message.id || !message.from || !message.content) {
            return false;
        }
        
        // Check timestamp (reject messages older than 24 hours)
        const now = Date.now();
        const messageTime = new Date(message.timestamp).getTime();
        if (now - messageTime > 24 * 60 * 60 * 1000) {
            return false;
        }
        
        return true;
    }

    processMessageQueue() {
        while (this.messageQueue.length > 0) {
            const message = this.messageQueue.shift();
            this.transmitMessage(message);
        }
    }

    transmitMessage(message) {
        // Send via WebRTC data channel
        if (this.dataChannel?.readyState === 'open') {
            this.dataChannel.send(JSON.stringify(message));
        } else {
            // Store for later transmission or use alternative method
            this.retryAttempts.set(message.id, (this.retryAttempts.get(message.id) || 0) + 1);
            
            if (this.retryAttempts.get(message.id) < 5) {
                // Retry later
                setTimeout(() => {
                    this.messageQueue.push(message);
                }, 5000 * this.retryAttempts.get(message.id));
            } else {
                console.warn('Message transmission failed after retries:', message.id);
                this.retryAttempts.delete(message.id);
            }
        }
    }

    syncWithPeers() {
        // In a real implementation, this would sync with peer nodes
        // For demo purposes, we'll simulate peer synchronization
        
        if (Math.random() < 0.1) { // 10% chance per cycle
            this.simulatePeerMessage();
        }
    }

    simulatePeerMessage() {
        const demoMessages = [
            { content: "Hello from another node! 🌐", from: "did:cloudless:peer001" },
            { content: "Network is looking good today ✅", from: "did:cloudless:peer002" },
            { content: "Satellite connection established 🛰️", from: "did:cloudless:sat001" },
            { content: "New edge AI model deployed 🧠", from: "did:cloudless:ai001" },
            { content: "Emergency protocols activated 🚨", from: "did:cloudless:emergency" }
        ];
        
        const randomMessage = demoMessages[Math.floor(Math.random() * demoMessages.length)];
        
        const message = {
            id: `msg_${Date.now()}_sim`,
            from: randomMessage.from,
            to: 'broadcast',
            type: 'text',
            content: randomMessage.content,
            timestamp: new Date(),
            encrypted: false,
            crdt: null
        };
        
        this.processMessage(message);
    }

    updateMessageList() {
        const messagesList = document.getElementById('messages-list');
        if (!messagesList) return;
        
        messagesList.innerHTML = '';
        
        // Show latest 10 messages
        const recentMessages = this.messages
            .sort((a, b) => new Date(b.timestamp) - new Date(a.timestamp))
            .slice(0, 10);
        
        recentMessages.forEach(message => {
            const messageElement = this.createMessageElement(message);
            messagesList.appendChild(messageElement);
        });
        
        // Auto-scroll to bottom
        messagesList.scrollTop = messagesList.scrollHeight;
    }

    createMessageElement(message) {
        const element = document.createElement('div');
        element.className = 'card p-md';
        
        const isOwn = message.from === this.identity.did;
        const fromName = isOwn ? 'You' : this.getPeerName(message.from);
        const timestamp = new Date(message.timestamp).toLocaleTimeString();
        
        element.innerHTML = `
            <div class="flex justify-between items-center mb-sm">
                <strong>${fromName}</strong>
                <span class="text-secondary" style="font-size: var(--text-small);">${timestamp}</span>
            </div>
            <div class="mb-sm">${message.content}</div>
            <div class="flex gap-sm" style="font-size: var(--text-small);">
                ${message.encrypted ? '<span title="Encrypted">🔒</span>' : ''}
                ${message.conflicts ? '<span title="Has conflicts">⚠️</span>' : ''}
                <span class="text-secondary">${message.from}</span>
            </div>
        `;
        
        return element;
    }

    getPeerName(did) {
        // Extract short ID from DID
        const shortId = did.split(':').pop();
        return `Peer_${shortId.substring(0, 8)}`;
    }

    cleanupOldMessages() {
        const oneDayAgo = Date.now() - 24 * 60 * 60 * 1000;
        this.messages = this.messages.filter(msg => 
            new Date(msg.timestamp).getTime() > oneDayAgo
        );
    }

    loadExistingMessages() {
        const saved = localStorage.getItem('cloudless-messages');
        if (saved) {
            try {
                this.messages = JSON.parse(saved);
                this.updateMessageList();
            } catch (error) {
                console.warn('Failed to load saved messages:', error);
            }
        }
    }

    saveMessages() {
        try {
            localStorage.setItem('cloudless-messages', JSON.stringify(this.messages));
        } catch (error) {
            console.warn('Failed to save messages:', error);
        }
    }

    updateConnectionState() {
        if (!this.peerConnection) return;
        
        const state = this.peerConnection.connectionState;
        
        switch (state) {
            case 'connected':
                this.connectionQuality = 'good';
                this.isConnected = true;
                break;
            case 'connecting':
                this.connectionQuality = 'fair';
                this.isConnected = false;
                break;
            case 'disconnected':
            case 'failed':
                this.connectionQuality = 'poor';
                this.isConnected = false;
                break;
            case 'closed':
                this.connectionQuality = 'offline';
                this.isConnected = false;
                break;
        }
        
        // Emit connection state change
        document.dispatchEvent(new CustomEvent('p2p:connection-changed', {
            detail: { state: this.connectionQuality, isConnected: this.isConnected }
        }));
    }

    // Public API methods
    checkForMessages() {
        // This would check for new messages from network
        // For now, we'll rely on the processing loop
    }

    openChat() {
        // Open dedicated chat interface
        console.log('💬 Opening chat interface');
        document.getElementById('message-input')?.focus();
    }

    handleNodeSelection(data) {
        // Handle when a node is selected in the network visualization
        console.log('Node selected:', data.nodeId);
        // Could initiate direct messaging with that node
    }

    pauseMessaging() {
        this.stopMessageProcessing();
    }

    resumeMessaging() {
        if (!this.processingInterval) {
            this.startMessageProcessing();
        }
    }

    getConnectionStatus() {
        return {
            isConnected: this.isConnected,
            quality: this.connectionQuality,
            peerCount: this.peers.size,
            messageCount: this.messages.length
        };
    }

    // Utility methods
    generateDID() {
        return 'did:' + Math.random().toString(36).substr(2, 16);
    }

    generateShortId() {
        return Math.random().toString(36).substr(2, 8);
    }

    generateAvatar() {
        const avatars = ['🤖', '🛰️', '💻', '📱', '🔗', '⚡', '🌐', '🚀'];
        return avatars[Math.floor(Math.random() * avatars.length)];
    }

    arrayBufferToBase64(buffer) {
        const bytes = new Uint8Array(buffer);
        let binary = '';
        for (let i = 0; i < bytes.byteLength; i++) {
            binary += String.fromCharCode(bytes[i]);
        }
        return btoa(binary);
    }

    base64ToArrayBuffer(base64) {
        const binary = atob(base64);
        const bytes = new Uint8Array(binary.length);
        for (let i = 0; i < binary.length; i++) {
            bytes[i] = binary.charCodeAt(i);
        }
        return bytes.buffer;
    }

    // Cleanup
    destroy() {
        this.stopMessageProcessing();
        this.saveMessages();
        
        if (this.dataChannel) {
            this.dataChannel.close();
        }
        
        if (this.peerConnection) {
            this.peerConnection.close();
        }
    }
}

// CRDT for conflict-free message operations
class MessageCRDT {
    constructor() {
        this.operations = [];
        this.timestamp = 0;
    }

    async generateOperation(op) {
        return {
            id: `op_${Date.now()}_${Math.random().toString(36).substr(2, 8)}`,
            timestamp: ++this.timestamp,
            nodeId: 'local',
            ...op
        };
    }

    checkConflicts(message) {
        // Simple conflict detection
        return this.operations.filter(op => 
            op.timestamp === message.crdt?.timestamp && 
            op.id !== message.crdt?.id
        );
    }

    mergeMessages(existing, newMessage) {
        // Merge new message with existing ones
        const messages = [...existing];
        
        // Check if message already exists
        const existingIndex = messages.findIndex(m => m.id === newMessage.id);
        
        if (existingIndex === -1) {
            messages.push(newMessage);
        } else {
            // Merge with existing (keep newer version)
            if (new Date(newMessage.timestamp) > new Date(messages[existingIndex].timestamp)) {
                messages[existingIndex] = newMessage;
            }
        }
        
        return messages;
    }
}

// Web Crypto API wrapper
class WebCryptoAPI {
    async generateAESKey() {
        return await window.crypto.subtle.generateKey(
            { name: 'AES-GCM', length: 256 },
            true,
            ['encrypt', 'decrypt']
        );
    }

    async encryptAES(data, key) {
        const encoder = new TextEncoder();
        const dataBuffer = encoder.encode(data);
        const iv = window.crypto.getRandomValues(new Uint8Array(12));
        
        const encrypted = await window.crypto.subtle.encrypt(
            { name: 'AES-GCM', iv },
            key,
            dataBuffer
        );
        
        return {
            encrypted: this.arrayBufferToBase64(encrypted),
            iv: this.arrayBufferToBase64(iv.buffer)
        };
    }

    arrayBufferToBase64(buffer) {
        const bytes = new Uint8Array(buffer);
        let binary = '';
        for (let i = 0; i < bytes.byteLength; i++) {
            binary += String.fromCharCode(bytes[i]);
        }
        return btoa(binary);
    }
}