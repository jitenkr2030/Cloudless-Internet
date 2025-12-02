// Cloudless Internet - Decentralized Storage Component
// IPFS-style distributed file storage

class DecentralizedStorage {
    constructor() {
        this.files = new Map();
        this.chunks = new Map();
        this.peers = new Map();
        this.storageQuota = 10 * 1024 * 1024; // 10MB default
        this.usedStorage = 0;
        this.uploadProgress = new Map();
        this.downloadProgress = new Map();
        
        // File operations
        this.fileReaders = new Map();
        this.encryption = new StorageEncryption();
        
        // Network synchronization
        this.syncInterval = null;
        this.replicationFactor = 3; // Replicate to 3 nodes
        this.chunkSize = 256 * 1024; // 256KB chunks
        
        this.initialize();
    }

    async initialize() {
        console.log('📁 Initializing Decentralized Storage...');
        
        // Load existing files
        await this.loadStoredFiles();
        
        // Setup periodic sync
        this.startSyncProcess();
        
        // Setup event listeners
        this.setupEventListeners();
        
        console.log('✅ Decentralized Storage initialized');
    }

    setupEventListeners() {
        // Handle app events
        document.addEventListener('cloudless:app:ready', () => {
            this.updateFileList();
        });
        
        // Handle network topology changes
        document.addEventListener('network:node-selected', (event) => {
            this.handleNodeSelection(event.detail);
        });
    }

    async loadStoredFiles() {
        try {
            const saved = localStorage.getItem('cloudless-files');
            if (saved) {
                const filesData = JSON.parse(saved);
                
                for (const [fileId, fileData] of Object.entries(filesData)) {
                    await this.restoreFile(fileData);
                }
                
                console.log(`📚 Loaded ${filesData.length} stored files`);
            }
        } catch (error) {
            console.error('Failed to load stored files:', error);
        }
    }

    async restoreFile(fileData) {
        const file = {
            ...fileData,
            localData: null // Will be loaded on demand
        };
        
        this.files.set(file.id, file);
        this.usedStorage += file.size;
    }

    startSyncProcess() {
        this.syncInterval = setInterval(() => {
            this.syncWithPeers();
            this.cleanupOrphanedFiles();
            this.updateAvailability();
        }, 5000);
    }

    async uploadFile(file) {
        console.log(`📤 Uploading file: ${file.name}`);
        
        try {
            const fileId = this.generateFileId();
            const chunks = await this.chunkFile(file);
            const encryptedChunks = await this.encryptChunks(chunks);
            
            const decentralizedFile = {
                id: fileId,
                name: file.name,
                size: file.size,
                type: file.type,
                cid: await this.generateCID(file),
                chunks: [],
                uploadedBy: await this.getLocalNodeId(),
                uploadedAt: new Date(),
                encryption: await this.encryption.generateMetadata(),
                availability: 0
            };
            
            // Upload chunks to network
            for (let i = 0; i < encryptedChunks.length; i++) {
                const chunkId = this.generateChunkId(fileId, i);
                const chunk = encryptedChunks[i];
                
                const chunkData = {
                    id: chunkId,
                    cid: chunk.cid,
                    size: chunk.data.length,
                    hash: chunk.hash,
                    storedBy: []
                };
                
                // Simulate distribution to peer nodes
                await this.distributeChunk(chunkData, chunk.data);
                
                decentralizedFile.chunks.push(chunkData);
            }
            
            // Store file metadata
            this.files.set(fileId, decentralizedFile);
            
            // Update progress
            this.uploadProgress.delete(fileId);
            
            // Save to local storage
            await this.saveFileMetadata(decentralizedFile);
            
            console.log(`✅ File uploaded: ${file.name} (${fileId})`);
            
            // Emit upload event
            document.dispatchEvent(new CustomEvent('storage:file-uploaded', {
                detail: { fileId, file: decentralizedFile }
            }));
            
            return decentralizedFile;
            
        } catch (error) {
            console.error('File upload failed:', error);
            this.uploadProgress.delete(fileId);
            throw error;
        }
    }

    async chunkFile(file) {
        const chunks = [];
        const reader = new FileReader();
        
        return new Promise((resolve, reject) => {
            reader.onload = (event) => {
                const data = event.target.result;
                const buffer = new Uint8Array(data);
                
                // Split into chunks
                for (let i = 0; i < buffer.length; i += this.chunkSize) {
                    const chunk = buffer.slice(i, i + this.chunkSize);
                    chunks.push(chunk);
                }
                
                resolve(chunks);
            };
            
            reader.onerror = reject;
            reader.readAsArrayBuffer(file);
        });
    }

    async encryptChunks(chunks) {
        const encryptedChunks = [];
        const key = await this.encryption.generateKey();
        
        for (let i = 0; i < chunks.length; i++) {
            const encrypted = await this.encryption.encryptChunk(chunks[i], key);
            const hash = await this.generateChunkHash(encrypted.data);
            
            encryptedChunks.push({
                cid: await this.generateCID(encrypted.data),
                data: encrypted.data,
                iv: encrypted.iv,
                hash: hash,
                key: encrypted.key
            });
        }
        
        return encryptedChunks;
    }

    async generateCID(data) {
        // Generate IPFS-style content identifier
        if (data instanceof Uint8Array) {
            const hash = await crypto.subtle.digest('SHA-256', data);
            return this.encodeCID(new Uint8Array(hash));
        }
        
        const hash = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(data));
        return this.encodeCID(new Uint8Array(hash));
    }

    encodeCID(hash) {
        // Simplified CID encoding
        const base58 = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz';
        const hex = Array.from(hash).map(b => b.toString(16).padStart(2, '0')).join('');
        
        // Convert hex to base58
        let num = BigInt('0x' + hex);
        let result = '';
        
        while (num > 0) {
            const remainder = num % BigInt(58);
            result = base58[Number(remainder)] + result;
            num = num / BigInt(58);
        }
        
        return `bafybeig${result}`;
    }

    async distributeChunk(chunkData, chunkDataBuffer) {
        // Simulate distributing chunk to peer nodes
        const availableNodes = this.getAvailableNodes();
        
        for (let i = 0; i < Math.min(this.replicationFactor, availableNodes.length); i++) {
            const node = availableNodes[i];
            
            // Simulate storing chunk on node
            chunkData.storedBy.push(node.id);
            
            // In a real implementation, this would actually transmit the chunk
            console.log(`📦 Chunk ${chunkData.id} stored on ${node.id}`);
        }
    }

    getAvailableNodes() {
        // Get available nodes from network visualization
        const nodes = [];
        
        // For demo, return simulated nodes
        const simulatedNodes = [
            { id: 'node-1', type: 'laptop', status: 'online', bandwidth: 500 },
            { id: 'node-2', type: 'mobile', status: 'online', bandwidth: 100 },
            { id: 'node-3', type: 'iot', status: 'online', bandwidth: 10 },
            { id: 'node-4', type: 'satellite', status: 'online', bandwidth: 1000 }
        ];
        
        return simulatedNodes.filter(node => node.status === 'online');
    }

    async downloadFile(fileId) {
        console.log(`📥 Downloading file: ${fileId}`);
        
        try {
            const file = this.files.get(fileId);
            if (!file) {
                throw new Error('File not found');
            }
            
            this.downloadProgress.set(fileId, 0);
            
            const chunks = [];
            
            // Download chunks from network
            for (let i = 0; i < file.chunks.length; i++) {
                const chunkData = file.chunks[i];
                const chunk = await this.fetchChunk(chunkData);
                chunks.push(chunk);
            }
            
            // Reassemble and decrypt file
            const reassembled = await this.reassembleChunks(chunks, file.encryption);
            const decrypted = await this.encryption.decryptFile(reassembled, file.encryption);
            
            // Create download
            const blob = new Blob([decrypted], { type: file.type });
            const url = URL.createObjectURL(blob);
            
            const a = document.createElement('a');
            a.href = url;
            a.download = file.name;
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            
            URL.revokeObjectURL(url);
            
            // Cleanup
            this.downloadProgress.delete(fileId);
            
            console.log(`✅ File downloaded: ${file.name}`);
            
            return blob;
            
        } catch (error) {
            console.error('File download failed:', error);
            this.downloadProgress.delete(fileId);
            throw error;
        }
    }

    async fetchChunk(chunkData) {
        // Simulate fetching chunk from peer nodes
        // In a real implementation, this would query the network
        
        // Find available node with the chunk
        const availableNode = chunkData.storedBy.find(nodeId => 
            this.getNodeStatus(nodeId) === 'online'
        );
        
        if (!availableNode) {
            throw new Error(`No available nodes have chunk ${chunkData.id}`);
        }
        
        // Simulate chunk data (in real implementation, would fetch from network)
        const simulatedChunk = new Uint8Array(chunkData.size);
        
        console.log(`📦 Fetched chunk ${chunkData.id} from ${availableNode}`);
        
        return {
            id: chunkData.id,
            data: simulatedChunk,
            iv: null, // Would be stored with chunk metadata
            key: null
        };
    }

    getNodeStatus(nodeId) {
        // Get node status from network visualization
        // For demo, assume all nodes are online
        return 'online';
    }

    async reassembleChunks(chunks, encryption) {
        // Reassemble chunks into original file
        const totalSize = chunks.reduce((sum, chunk) => sum + chunk.data.length, 0);
        const reassembled = new Uint8Array(totalSize);
        
        let offset = 0;
        for (const chunk of chunks) {
            reassembled.set(chunk.data, offset);
            offset += chunk.data.length;
        }
        
        return reassembled;
    }

    async generateChunkHash(data) {
        const hash = await crypto.subtle.digest('SHA-256', data);
        return Array.from(new Uint8Array(hash))
            .map(b => b.toString(16).padStart(2, '0'))
            .join('');
    }

    async saveFileMetadata(file) {
        try {
            const saved = localStorage.getItem('cloudless-files') || '{}';
            const filesData = JSON.parse(saved);
            
            // Remove large data fields for storage efficiency
            const metadata = { ...file };
            delete metadata.localData;
            
            filesData[file.id] = metadata;
            
            localStorage.setItem('cloudless-files', JSON.stringify(filesData));
        } catch (error) {
            console.error('Failed to save file metadata:', error);
        }
    }

    updateFileList() {
        const filesList = document.getElementById('files-list');
        if (!filesList) return;
        
        filesList.innerHTML = '';
        
        const files = Array.from(this.files.values())
            .sort((a, b) => new Date(b.uploadedAt) - new Date(a.uploadedAt));
        
        if (files.length === 0) {
            filesList.innerHTML = '<p class="text-secondary">No files stored yet</p>';
            return;
        }
        
        files.forEach(file => {
            const fileElement = this.createFileElement(file);
            filesList.appendChild(fileElement);
        });
    }

    createFileElement(file) {
        const element = document.createElement('div');
        element.className = 'card p-md';
        
        const size = this.formatBytes(file.size);
        const availability = file.availability || 0;
        const uploadDate = new Date(file.uploadedAt).toLocaleDateString();
        
        element.innerHTML = `
            <div class="flex items-center justify-between mb-sm">
                <div>
                    <strong>${file.name}</strong>
                    <div class="text-secondary" style="font-size: var(--text-small);">
                        ${size} • ${uploadDate}
                    </div>
                </div>
                <div class="flex gap-sm">
                    <button class="btn" onclick="storageInstance.downloadFile('${file.id}')" title="Download">
                        📥
                    </button>
                    <button class="btn" onclick="storageInstance.shareFile('${file.id}')" title="Share">
                        🔗
                    </button>
                </div>
            </div>
            <div class="flex items-center gap-sm" style="font-size: var(--text-small);">
                <span class="status-indicator ${availability > 50 ? 'online' : 'warning'}"></span>
                <span>${availability}% available</span>
                <span class="text-secondary">CID: ${file.cid.substring(0, 12)}...</span>
            </div>
        `;
        
        return element;
    }

    updateAvailability() {
        // Update availability statistics for all files
        this.files.forEach(file => {
            const availability = this.calculateFileAvailability(file);
            file.availability = availability;
        });
        
        // Save updated availability
        this.saveAllMetadata();
    }

    calculateFileAvailability(file) {
        if (!file.chunks || file.chunks.length === 0) return 0;
        
        let availableChunks = 0;
        
        file.chunks.forEach(chunk => {
            const onlineNodes = chunk.storedBy.filter(nodeId => 
                this.getNodeStatus(nodeId) === 'online'
            );
            
            if (onlineNodes.length > 0) {
                availableChunks++;
            }
        });
        
        return Math.round((availableChunks / file.chunks.length) * 100);
    }

    saveAllMetadata() {
        try {
            const filesData = {};
            
            this.files.forEach((file, fileId) => {
                const metadata = { ...file };
                delete metadata.localData;
                filesData[fileId] = metadata;
            });
            
            localStorage.setItem('cloudless-files', JSON.stringify(filesData));
        } catch (error) {
            console.error('Failed to save all metadata:', error);
        }
    }

    syncWithPeers() {
        // Simulate synchronization with peer nodes
        // In a real implementation, this would exchange file lists with peers
        
        if (Math.random() < 0.1) { // 10% chance per cycle
            this.simulatePeerSync();
        }
    }

    simulatePeerSync() {
        // Simulate discovering files from peer nodes
        const demoFiles = [
            { cid: 'bafybeigabc123', name: 'distributed-whitepaper.pdf', size: 2048576 },
            { cid: 'bafybeigdef456', name: 'mesh-network-diagram.png', size: 1024768 },
            { cid: 'bafybeigghi789', name: 'edge-ai-model.bin', size: 52428800 },
            { cid: 'bafybeigjkl012', name: 'emergency-protocols.json', size: 65536 }
        ];
        
        const randomFile = demoFiles[Math.floor(Math.random() * demoFiles.length)];
        
        console.log(`🔗 Discovered file from peer: ${randomFile.name}`);
        
        // Emit discovery event
        document.dispatchEvent(new CustomEvent('storage:file-discovered', {
            detail: randomFile
        }));
    }

    cleanupOrphanedFiles() {
        const oneWeekAgo = Date.now() - 7 * 24 * 60 * 60 * 1000;
        
        this.files.forEach((file, fileId) => {
            const uploadedTime = new Date(file.uploadedAt).getTime();
            
            if (uploadedTime < oneWeekAgo && file.availability < 10) {
                console.log(`🗑️ Cleaning up orphaned file: ${file.name}`);
                this.files.delete(fileId);
            }
        });
    }

    // Public API methods
    showFileDialog(operation) {
        if (operation === 'upload') {
            const input = document.createElement('input');
            input.type = 'file';
            input.multiple = true;
            
            input.onchange = async (event) => {
                const files = Array.from(event.target.files);
                
                for (const file of files) {
                    if (this.usedStorage + file.size > this.storageQuota) {
                        alert(`Storage quota exceeded. Cannot upload ${file.name}`);
                        continue;
                    }
                    
                    this.uploadProgress.set(file.name, 0);
                    
                    try {
                        await this.uploadFile(file);
                        this.usedStorage += file.size;
                        this.updateFileList();
                    } catch (error) {
                        console.error(`Upload failed for ${file.name}:`, error);
                        alert(`Upload failed for ${file.name}: ${error.message}`);
                    }
                }
            };
            
            input.click();
        } else if (operation === 'download') {
            // Show file selection dialog
            this.showFileSelectionDialog();
        }
    }

    showFileSelectionDialog() {
        const files = Array.from(this.files.values());
        
        if (files.length === 0) {
            alert('No files available for download');
            return;
        }
        
        const fileNames = files.map(file => file.name).join('\n');
        const selection = prompt(`Available files:\n${fileNames}\n\nEnter filename to download:`);
        
        if (selection) {
            const file = files.find(f => f.name === selection);
            if (file) {
                this.downloadFile(file.id);
            } else {
                alert('File not found');
            }
        }
    }

    showFileManager() {
        // Open dedicated file manager interface
        console.log('📁 Opening file manager');
        this.updateFileList();
    }

    shareFile(fileId) {
        const file = this.files.get(fileId);
        if (!file) return;
        
        // Generate shareable link
        const shareData = {
            cid: file.cid,
            name: file.name,
            size: file.size,
            type: file.type
        };
        
        const shareString = btoa(JSON.stringify(shareData));
        const shareLink = `cloudless://file/${shareString}`;
        
        // Copy to clipboard
        navigator.clipboard.writeText(shareLink).then(() => {
            alert('Share link copied to clipboard!');
        }).catch(() => {
            // Fallback for older browsers
            prompt('Copy this share link:', shareLink);
        });
        
        console.log('🔗 File shared:', shareLink);
    }

    getStorageStats() {
        return {
            totalFiles: this.files.size,
            usedStorage: this.usedStorage,
            storageQuota: this.storageQuota,
            storageUtilization: (this.usedStorage / this.storageQuota) * 100,
            averageAvailability: this.calculateAverageAvailability()
        };
    }

    calculateAverageAvailability() {
        if (this.files.size === 0) return 0;
        
        const totalAvailability = Array.from(this.files.values())
            .reduce((sum, file) => sum + (file.availability || 0), 0);
        
        return totalAvailability / this.files.size;
    }

    handleNodeSelection(data) {
        // Handle node selection for storage operations
        console.log('Node selected for storage:', data.nodeId);
    }

    // Utility methods
    formatBytes(bytes) {
        if (bytes === 0) return '0 B';
        const k = 1024;
        const sizes = ['B', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    }

    generateFileId() {
        return 'file_' + Math.random().toString(36).substr(2, 16);
    }

    generateChunkId(fileId, index) {
        return `${fileId}_chunk_${index}`;
    }

    async getLocalNodeId() {
        // Get local node identifier
        const identity = localStorage.getItem('cloudless-identity');
        if (identity) {
            const parsed = JSON.parse(identity);
            return parsed.did;
        }
        return 'did:cloudless:local';
    }

    // Cleanup
    destroy() {
        if (this.syncInterval) {
            clearInterval(this.syncInterval);
        }
        
        this.saveAllMetadata();
        
        this.fileReaders.clear();
        this.uploadProgress.clear();
        this.downloadProgress.clear();
    }
}

// Encryption for storage operations
class StorageEncryption {
    constructor() {
        this.algorithm = 'AES-GCM';
        this.keyLength = 256;
    }

    async generateKey() {
        return await crypto.subtle.generateKey(
            { name: this.algorithm, length: this.keyLength },
            true,
            ['encrypt', 'decrypt']
        );
    }

    async generateMetadata() {
        const key = await this.generateKey();
        const exported = await crypto.subtle.exportKey('raw', key);
        
        return {
            algorithm: this.algorithm,
            keyLength: this.keyLength,
            keyHash: await this.hashKey(exported),
            createdAt: new Date().toISOString()
        };
    }

    async encryptChunk(chunk, key) {
        const iv = crypto.getRandomValues(new Uint8Array(12));
        const encrypted = await crypto.subtle.encrypt(
            { name: this.algorithm, iv },
            key,
            chunk
        );
        
        return {
            data: new Uint8Array(encrypted),
            iv: iv,
            key: key
        };
    }

    async decryptFile(data, metadata) {
        // Reconstruct key from metadata (in real implementation)
        // For demo, we'll assume we have the key
        
        const decrypted = await crypto.subtle.decrypt(
            { name: this.algorithm, iv: new Uint8Array(12) },
            null, // Would use stored key
            data
        );
        
        return new Uint8Array(decrypted);
    }

    async hashKey(keyData) {
        const hash = await crypto.subtle.digest('SHA-256', keyData);
        return Array.from(new Uint8Array(hash))
            .map(b => b.toString(16).padStart(2, '0'))
            .join('');
    }
}