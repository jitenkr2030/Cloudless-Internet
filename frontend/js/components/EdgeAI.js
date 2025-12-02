// Cloudless Internet - Edge AI Component
// Local AI processing without cloud dependency

class EdgeAI {
    constructor() {
        this.models = new Map();
        this.inferenceHistory = [];
        this.localCapabilities = {
            maxModelSize: 100 * 1024 * 1024, // 100MB max
            maxComputeUnits: 4, // CPU cores available
            availableMemory: 4 * 1024 * 1024 * 1024, // 4GB RAM
            gpuSupport: false
        };
        
        this.activeInferences = new Map();
        this.modelCache = new Map();
        
        this.initialize();
    }

    async initialize() {
        console.log('🧠 Initializing Edge AI...');
        
        // Load demo models
        await this.loadDemoModels();
        
        // Setup model cache
        this.setupModelCache();
        
        // Initialize inference engine
        await this.initializeInferenceEngine();
        
        console.log('✅ Edge AI initialized');
    }

    async loadDemoModels() {
        const demoModels = [
            {
                id: 'text-classifier',
                name: 'Text Classifier',
                type: 'nlp',
                description: 'Classify text sentiment and intent',
                modelSize: 2 * 1024 * 1024, // 2MB
                inferenceTime: 50,
                accuracy: 0.92,
                deviceRequirements: {
                    minRAM: 256 * 1024 * 1024, // 256MB
                    minCompute: 1
                },
                version: '1.0.0',
                status: 'deployed',
                capabilities: ['sentiment', 'intent', 'keywords']
            },
            {
                id: 'image-recognizer',
                name: 'Image Recognizer',
                type: 'vision',
                description: 'Recognize objects and faces in images',
                modelSize: 15 * 1024 * 1024, // 15MB
                inferenceTime: 200,
                accuracy: 0.89,
                deviceRequirements: {
                    minRAM: 512 * 1024 * 1024, // 512MB
                    minCompute: 2
                },
                version: '2.1.0',
                status: 'deployed',
                capabilities: ['objects', 'faces', 'text']
            },
            {
                id: 'speech-to-text',
                name: 'Speech to Text',
                type: 'audio',
                description: 'Convert speech to text locally',
                modelSize: 8 * 1024 * 1024, // 8MB
                inferenceTime: 300,
                accuracy: 0.94,
                deviceRequirements: {
                    minRAM: 256 * 1024 * 1024, // 256MB
                    minCompute: 1
                },
                version: '1.3.0',
                status: 'deployed',
                capabilities: ['speech', 'transcription', 'multilingual']
            },
            {
                id: 'anomaly-detector',
                name: 'Network Anomaly Detector',
                type: 'security',
                description: 'Detect suspicious network activity',
                modelSize: 1 * 1024 * 1024, // 1MB
                inferenceTime: 25,
                accuracy: 0.96,
                deviceRequirements: {
                    minRAM: 128 * 1024 * 1024, // 128MB
                    minCompute: 1
                },
                version: '1.5.0',
                status: 'deployed',
                capabilities: ['anomaly', 'security', 'network']
            },
            {
                id: 'predictive-analytics',
                name: 'Predictive Analytics',
                type: 'prediction',
                description: 'Predict network and system behavior',
                modelSize: 5 * 1024 * 1024, // 5MB
                inferenceTime: 100,
                accuracy: 0.88,
                deviceRequirements: {
                    minRAM: 256 * 1024 * 1024, // 256MB
                    minCompute: 2
                },
                version: '1.2.0',
                status: 'testing',
                capabilities: ['prediction', 'forecasting', 'analytics']
            }
        ];
        
        demoModels.forEach(model => {
            this.models.set(model.id, {
                ...model,
                loaded: false,
                lastUsed: null,
                usageCount: 0,
                localPath: null
            });
        });
        
        console.log(`📦 Loaded ${demoModels.length} AI models`);
    }

    setupModelCache() {
        // Setup IndexedDB for model storage
        this.setupModelStorage();
    }

    async setupModelStorage() {
        return new Promise((resolve, reject) => {
            const request = indexedDB.open('cloudless-ai-models', 1);
            
            request.onerror = () => reject(request.error);
            request.onsuccess = () => {
                this.modelDB = request.result;
                resolve();
            };
            
            request.onupgradeneeded = (event) => {
                const db = event.target.result;
                if (!db.objectStoreNames.contains('models')) {
                    db.createObjectStore('models', { keyPath: 'id' });
                }
                if (!db.objectStoreNames.contains('inferences')) {
                    db.createObjectStore('inferences', { keyPath: 'id', autoIncrement: true });
                }
            };
        });
    }

    async initializeInferenceEngine() {
        // Initialize the local inference engine
        // In a real implementation, this would load actual ML libraries
        
        // Check device capabilities
        await this.checkDeviceCapabilities();
        
        // Preload essential models
        await this.preloadEssentialModels();
    }

    async checkDeviceCapabilities() {
        // Check available system resources
        if ('memory' in performance) {
            const memoryInfo = (performance as any).memory;
            this.availableMemory = memoryInfo.jsHeapSizeLimit || 4294967296; // 4GB fallback
        }
        
        // Check for WebAssembly support
        this.wasmSupported = typeof WebAssembly === 'object';
        
        // Check for WebGPU (future enhancement)
        this.webgpuSupported = 'gpu' in navigator;
        
        console.log('🔍 Device capabilities:', {
            memory: this.formatBytes(this.availableMemory),
            wasm: this.wasmSupported,
            webgpu: this.webgpuSupported
        });
    }

    async preloadEssentialModels() {
        const essentialModels = ['text-classifier', 'anomaly-detector'];
        
        for (const modelId of essentialModels) {
            try {
                await this.loadModel(modelId);
                console.log(`✅ Preloaded model: ${modelId}`);
            } catch (error) {
                console.warn(`Failed to preload model ${modelId}:`, error);
            }
        }
    }

    async loadModel(modelId) {
        const model = this.models.get(modelId);
        if (!model) {
            throw new Error(`Model not found: ${modelId}`);
        }
        
        // Check if model meets device requirements
        if (!this.canRunModel(model)) {
            throw new Error(`Device doesn't meet requirements for model ${modelId}`);
        }
        
        try {
            // Simulate model loading
            const loadTime = Math.random() * 1000 + 500; // 500-1500ms
            
            await new Promise(resolve => setTimeout(resolve, loadTime));
            
            model.loaded = true;
            model.localPath = `local://models/${modelId}.bin`;
            model.lastUsed = new Date();
            
            // Cache model
            await this.cacheModel(modelId, model);
            
            console.log(`🧠 Model loaded: ${model.name}`);
            
            return model;
            
        } catch (error) {
            console.error(`Failed to load model ${modelId}:`, error);
            throw error;
        }
    }

    canRunModel(model) {
        const req = model.deviceRequirements;
        
        return (
            req.minRAM <= this.localCapabilities.availableMemory &&
            req.minCompute <= this.localCapabilities.maxComputeUnits
        );
    }

    async cacheModel(modelId, modelData) {
        try {
            const transaction = this.modelDB.transaction(['models'], 'readwrite');
            const store = transaction.objectStore('models');
            
            await store.put({
                id: modelId,
                data: modelData,
                cachedAt: new Date()
            });
            
            console.log(`💾 Model cached: ${modelId}`);
            
        } catch (error) {
            console.warn('Failed to cache model:', error);
        }
    }

    async runInference(modelId, input, options = {}) {
        const model = this.models.get(modelId);
        if (!model || !model.loaded) {
            throw new Error(`Model not loaded: ${modelId}`);
        }
        
        const inferenceId = `inf_${Date.now()}_${Math.random().toString(36).substr(2, 8)}`;
        
        try {
            console.log(`🧮 Running inference: ${model.name}`);
            
            // Record inference start
            const inference = {
                id: inferenceId,
                modelId,
                input,
                startTime: Date.now(),
                status: 'running'
            };
            
            this.activeInferences.set(inferenceId, inference);
            
            // Run inference
            const result = await this.executeInference(model, input, options);
            
            // Update inference record
            const endTime = Date.now();
            const duration = endTime - inference.startTime;
            
            inference.status = 'completed';
            inference.result = result;
            inference.duration = duration;
            inference.endTime = endTime;
            
            // Update model usage
            model.usageCount++;
            model.lastUsed = new Date();
            
            // Store inference history
            this.inferenceHistory.push(inference);
            
            // Limit history size
            if (this.inferenceHistory.length > 1000) {
                this.inferenceHistory = this.inferenceHistory.slice(-500);
            }
            
            console.log(`✅ Inference completed: ${model.name} (${duration}ms)`);
            
            // Emit inference event
            document.dispatchEvent(new CustomEvent('ai:inference-completed', {
                detail: { inferenceId, modelId, result, duration }
            }));
            
            return result;
            
        } catch (error) {
            console.error(`Inference failed for ${modelId}:`, error);
            
            const inference = this.activeInferences.get(inferenceId);
            if (inference) {
                inference.status = 'failed';
                inference.error = error.message;
            }
            
            throw error;
        } finally {
            this.activeInferences.delete(inferenceId);
        }
    }

    async executeInference(model, input, options) {
        // Simulate AI inference based on model type
        await new Promise(resolve => setTimeout(resolve, model.inferenceTime));
        
        switch (model.type) {
            case 'nlp':
                return this.executeNLPInference(model, input);
            case 'vision':
                return this.executeVisionInference(model, input);
            case 'audio':
                return this.executeAudioInference(model, input);
            case 'security':
                return this.executeSecurityInference(model, input);
            case 'prediction':
                return this.executePredictionInference(model, input);
            default:
                throw new Error(`Unknown model type: ${model.type}`);
        }
    }

    executeNLPInference(model, input) {
        // Simulate NLP inference
        const sentimentAnalysis = {
            sentiment: Math.random() > 0.5 ? 'positive' : 'negative',
            confidence: Math.random() * 0.4 + 0.6, // 0.6-1.0
            emotions: ['neutral', 'happy', 'sad', 'angry'].slice(0, 2)
        };
        
        const intentClassification = {
            intent: ['question', 'request', 'statement', 'greeting'][Math.floor(Math.random() * 4)],
            confidence: Math.random() * 0.3 + 0.7
        };
        
        const keywordExtraction = {
            keywords: ['cloudless', 'internet', 'network', 'ai', 'decentralized'].slice(0, 3),
            entities: ['Cloudless Internet', 'AI', 'Network'].slice(0, 2)
        };
        
        return {
            sentiment: sentimentAnalysis,
            intent: intentClassification,
            keywords: keywordExtraction,
            processedText: input.substring(0, 100) + (input.length > 100 ? '...' : '')
        };
    }

    executeVisionInference(model, input) {
        // Simulate computer vision inference
        const objectDetection = {
            objects: [
                { class: 'person', confidence: 0.95, bbox: [100, 50, 80, 120] },
                { class: 'computer', confidence: 0.87, bbox: [200, 100, 60, 40] }
            ].slice(0, Math.floor(Math.random() * 3) + 1)
        };
        
        const faceDetection = {
            faces: Math.floor(Math.random() * 3),
            emotions: ['neutral', 'happy', 'focused'].slice(0, 2)
        };
        
        const textRecognition = {
            detected: Math.random() > 0.5,
            text: 'CLOUDLESS INTERNET',
            confidence: Math.random() * 0.2 + 0.8
        };
        
        return {
            objects: objectDetection,
            faces: faceDetection,
            text: textRecognition,
            imageSize: { width: 800, height: 600 }
        };
    }

    executeAudioInference(model, input) {
        // Simulate speech-to-text inference
        const speechToText = {
            transcription: 'Hello, this is the cloudless internet speaking.',
            confidence: Math.random() * 0.15 + 0.85,
            language: 'en-US',
            duration: Math.random() * 10 + 5 // 5-15 seconds
        };
        
        const audioAnalysis = {
            volume: Math.random() * 100,
            frequency: Math.random() * 8000 + 1000, // 1-9kHz
            noiseLevel: Math.random() * 0.3
        };
        
        return {
            speech: speechToText,
            audio: audioAnalysis
        };
    }

    executeSecurityInference(model, input) {
        // Simulate security/anomaly detection
        const anomalyDetection = {
            anomalyScore: Math.random() * 100,
            threatLevel: ['low', 'medium', 'high'][Math.floor(Math.random() * 3)],
            anomalies: [
                'unusual traffic pattern',
                'potential DDoS attempt',
                'unknown device connection'
            ].slice(0, Math.floor(Math.random() * 2) + 1)
        };
        
        const networkAnalysis = {
            connections: Math.floor(Math.random() * 50) + 10,
            bandwidth: Math.random() * 1000 + 100, // Mbps
            latency: Math.random() * 50 + 10 // ms
        };
        
        return {
            security: anomalyDetection,
            network: networkAnalysis
        };
    }

    executePredictionInference(model, input) {
        // Simulate predictive analytics
        const networkPrediction = {
            loadPrediction: Math.random() * 100,
            failureProbability: Math.random() * 0.1,
            recommendedActions: [
                'increase bandwidth allocation',
                'activate backup nodes',
                'reroute traffic'
            ].slice(0, 2)
        };
        
        const performanceForecast = {
            throughput: Math.random() * 1000 + 500,
            latency: Math.random() * 50 + 10,
            availability: Math.random() * 0.1 + 0.9 // 90-100%
        };
        
        return {
            network: networkPrediction,
            performance: performanceForecast,
            timeHorizon: '24 hours'
        };
    }

    updateModelList() {
        const modelsList = document.getElementById('ai-models');
        if (!modelsList) return;
        
        modelsList.innerHTML = '';
        
        const models = Array.from(this.models.values())
            .sort((a, b) => {
                // Sort by status (deployed first), then by usage
                if (a.status !== b.status) {
                    return a.status === 'deployed' ? -1 : 1;
                }
                return b.usageCount - a.usageCount;
            });
        
        if (models.length === 0) {
            modelsList.innerHTML = '<p class="text-secondary">No AI models loaded</p>';
            return;
        }
        
        models.forEach(model => {
            const modelElement = this.createModelElement(model);
            modelsList.appendChild(modelElement);
        });
    }

    createModelElement(model) {
        const element = document.createElement('div');
        element.className = 'card p-md';
        
        const statusColor = model.status === 'deployed' ? 'online' : 
                           model.status === 'testing' ? 'warning' : 'offline';
        const statusText = model.status === 'deployed' ? 'Ready' : 
                          model.status === 'testing' ? 'Testing' : 'Loading';
        
        element.innerHTML = `
            <div class="flex items-center justify-between mb-sm">
                <div>
                    <strong>${model.name}</strong>
                    <div class="text-secondary" style="font-size: var(--text-small);">
                        ${model.type} • ${this.formatBytes(model.modelSize)}
                    </div>
                </div>
                <div class="flex items-center gap-sm">
                    <span class="status-indicator ${statusColor}"></span>
                    <span style="font-size: var(--text-small);">${statusText}</span>
                </div>
            </div>
            <p class="mb-sm" style="font-size: var(--text-small);">${model.description}</p>
            <div class="flex items-center justify-between">
                <div class="flex gap-sm" style="font-size: var(--text-small);">
                    <span>Accuracy: ${(model.accuracy * 100).toFixed(1)}%</span>
                    <span>Latency: ${model.inferenceTime}ms</span>
                    <span>Used: ${model.usageCount}x</span>
                </div>
                <button class="btn btn-primary" onclick="aiInstance.testModel('${model.id}')" 
                        ${model.status !== 'deployed' ? 'disabled' : ''}>
                    Test
                </button>
            </div>
        `;
        
        return element;
    }

    async testModel(modelId) {
        const model = this.models.get(modelId);
        if (!model) return;
        
        try {
            console.log(`🧪 Testing model: ${model.name}`);
            
            // Generate test input based on model type
            const testInput = this.generateTestInput(model.type);
            
            // Run inference
            const result = await this.runInference(modelId, testInput);
            
            // Show result in a modal or notification
            this.showTestResult(model, result);
            
        } catch (error) {
            console.error(`Model test failed: ${error}`);
            this.showNotification(`Test failed: ${error.message}`, 'error');
        }
    }

    generateTestInput(modelType) {
        switch (modelType) {
            case 'nlp':
                return "The cloudless internet is revolutionizing how we communicate and share data.";
            case 'vision':
                return "data:image/jpeg;base64,/9j/4AAQSkZJRgABAQAAAQ..."; // Simulated image data
            case 'audio':
                return "data:audio/wav;base64,UklGRnoGAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQoGAACBhYqFbF1fdJivrJBhNjVgodDbq2EcBj+a2/LDciUFLIHO8tiJNwgZaLvt559NEAxQp+PwtmMcBjiR1/LMeSwFJHfH8N2QQAoUXrTp66hVFApGn+DyvmMaCjON1PPSdiMFl...";
            case 'security':
                return JSON.stringify({
                    timestamp: Date.now(),
                    sourceIP: "192.168.1.100",
                    destIP: "192.168.1.1",
                    protocol: "TCP",
                    port: 80,
                    payloadSize: 1024
                });
            case 'prediction':
                return JSON.stringify({
                    currentTime: Date.now(),
                    networkLoad: 75,
                    activeConnections: 150,
                    bandwidth: 800,
                    latency: 25
                });
            default:
                return "test input";
        }
    }

    showTestResult(model, result) {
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
            <div class="card" style="max-width: 600px; max-height: 80vh; overflow-y: auto;">
                <div class="flex items-center justify-between mb-md">
                    <h3>🧪 AI Model Test Result</h3>
                    <button class="btn" onclick="this.closest('[style*=position: fixed]').remove()">✕</button>
                </div>
                <div class="mb-md">
                    <h4>${model.name}</h4>
                    <p class="text-secondary">${model.description}</p>
                </div>
                <div class="card" style="background: var(--bg-surface-2);">
                    <h4 class="mb-sm">Result:</h4>
                    <pre style="font-family: var(--font-data); font-size: var(--text-small); white-space: pre-wrap; max-height: 300px; overflow-y: auto;">${JSON.stringify(result, null, 2)}</pre>
                </div>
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

    // Public API methods
    async processQuery(query) {
        try {
            const input = document.getElementById('ai-query');
            const queryText = query || input?.value?.trim();
            
            if (!queryText) {
                this.showNotification('Please enter a query', 'warning');
                return;
            }
            
            // Determine best model for the query
            const modelId = this.selectBestModel(queryText);
            
            if (!modelId) {
                this.showNotification('No suitable model found for query', 'warning');
                return;
            }
            
            // Run inference
            const result = await this.runInference(modelId, queryText);
            
            // Display result
            this.displayQueryResult(result);
            
            input.value = '';
            
        } catch (error) {
            console.error('Query processing failed:', error);
            this.showNotification(`Processing failed: ${error.message}`, 'error');
        }
    }

    selectBestModel(query) {
        const queryLower = query.toLowerCase();
        
        // Simple model selection logic
        if (queryLower.includes('image') || queryLower.includes('picture') || queryLower.includes('visual')) {
            return 'image-recognizer';
        } else if (queryLower.includes('security') || queryLower.includes('anomaly') || queryLower.includes('threat')) {
            return 'anomaly-detector';
        } else if (queryLower.includes('predict') || queryLower.includes('forecast') || queryLower.includes('future')) {
            return 'predictive-analytics';
        } else if (queryLower.includes('audio') || queryLower.includes('speech') || queryLower.includes('voice')) {
            return 'speech-to-text';
        } else {
            return 'text-classifier'; // Default
        }
    }

    displayQueryResult(result) {
        // Create a result display
        const resultDiv = document.createElement('div');
        resultDiv.className = 'card p-md mt-md';
        resultDiv.innerHTML = `
            <h4 class="mb-sm">🧠 AI Result</h4>
            <div style="font-family: var(--font-data); font-size: var(--text-small);">
                <pre>${JSON.stringify(result, null, 2)}</pre>
            </div>
        `;
        
        // Insert after AI section
        const aiSection = document.querySelector('.card:has(#ai-models)');
        if (aiSection) {
            aiSection.parentNode.insertBefore(resultDiv, aiSection.nextSibling);
            
            // Remove old results after 30 seconds
            setTimeout(() => {
                resultDiv.remove();
            }, 30000);
        }
    }

    openVisionDemo() {
        // Open computer vision demonstration
        const input = document.createElement('input');
        input.type = 'file';
        input.accept = 'image/*';
        
        input.onchange = async (event) => {
            const file = (event.target as HTMLInputElement).files?.[0];
            if (file) {
                try {
                    await this.runInference('image-recognizer', file);
                    this.showNotification('Image analysis completed!', 'success');
                } catch (error) {
                    this.showNotification('Image analysis failed', 'error');
                }
            }
        };
        
        input.click();
    }

    getModelStats() {
        const totalModels = this.models.size;
        const loadedModels = Array.from(this.models.values()).filter(m => m.loaded).length;
        const totalInferences = this.inferenceHistory.length;
        const activeInferences = this.activeInferences.size;
        
        return {
            totalModels,
            loadedModels,
            loadingProgress: (loadedModels / totalModels) * 100,
            totalInferences,
            activeInferences,
            averageLatency: this.calculateAverageLatency(),
            successRate: this.calculateSuccessRate()
        };
    }

    calculateAverageLatency() {
        const completedInferences = this.inferenceHistory.filter(i => i.status === 'completed');
        if (completedInferences.length === 0) return 0;
        
        const totalLatency = completedInferences.reduce((sum, i) => sum + i.duration, 0);
        return totalLatency / completedInferences.length;
    }

    calculateSuccessRate() {
        if (this.inferenceHistory.length === 0) return 100;
        
        const successful = this.inferenceHistory.filter(i => i.status === 'completed').length;
        return (successful / this.inferenceHistory.length) * 100;
    }

    // Utility methods
    formatBytes(bytes) {
        if (bytes === 0) return '0 B';
        const k = 1024;
        const sizes = ['B', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    }

    // Cleanup
    destroy() {
        this.inferenceHistory = [];
        this.activeInferences.clear();
        this.modelCache.clear();
        
        if (this.modelDB) {
            this.modelDB.close();
        }
    }
}