// Cloudless Internet - Network Visualization Component
// Real-time mesh network topology visualization

class NetworkVisualization {
    constructor(canvasId) {
        this.canvas = document.getElementById(canvasId);
        this.ctx = this.canvas?.getContext('2d');
        this.width = this.canvas?.width || 800;
        this.height = this.canvas?.height || 500;
        
        this.nodes = new Map();
        this.links = [];
        this.animationFrame = null;
        this.isAnimating = false;
        this.layout = 'force-directed'; // 'force-directed', 'circular', 'hierarchical'
        this.zoom = 1;
        this.centerX = this.width / 2;
        this.centerY = this.height / 2;
        
        this.metrics = {
            totalNodes: 0,
            onlineNodes: 0,
            totalBandwidth: 0,
            uptime: 100,
            averageLatency: 0,
            lastUpdate: Date.now()
        };
        
        // Initialize canvas
        this.setupCanvas();
        
        // Setup interaction handlers
        this.setupInteraction();
    }

    async initialize() {
        if (!this.canvas || !this.ctx) {
            throw new Error('Canvas not found or not supported');
        }

        console.log('🌐 Initializing Network Visualization...');
        
        // Set up D3 force simulation
        this.setupD3Simulation();
        
        // Start animation loop
        this.startAnimation();
        
        console.log('✅ Network Visualization initialized');
    }

    setupCanvas() {
        // Set canvas size
        this.resizeCanvas();
        
        // Add resize listener
        window.addEventListener('resize', () => {
            this.resizeCanvas();
        });
    }

    resizeCanvas() {
        const container = this.canvas?.parentElement;
        if (container) {
            const rect = container.getBoundingClientRect();
            this.canvas.width = rect.width;
            this.canvas.height = rect.height;
            this.width = rect.width;
            this.height = rect.height;
        }
    }

    setupInteraction() {
        if (!this.canvas) return;
        
        let isDragging = false;
        let dragStart = { x: 0, y: 0 };
        let initialCenter = { x: this.centerX, y: this.centerY };
        
        // Mouse events
        this.canvas.addEventListener('mousedown', (e) => {
            const rect = this.canvas.getBoundingClientRect();
            const x = (e.clientX - rect.left - this.centerX) / this.zoom;
            const y = (e.clientY - rect.top - this.centerY) / this.zoom;
            
            // Check if clicking on a node
            const clickedNode = this.getNodeAt(x, y);
            if (clickedNode) {
                this.selectNode(clickedNode.id);
            } else {
                isDragging = true;
                dragStart = { x: e.clientX, y: e.clientY };
                initialCenter = { x: this.centerX, y: this.centerY };
            }
        });
        
        this.canvas.addEventListener('mousemove', (e) => {
            if (isDragging) {
                const rect = this.canvas.getBoundingClientRect();
                const dx = e.clientX - dragStart.x;
                const dy = e.clientY - dragStart.y;
                
                this.centerX = initialCenter.x + dx;
                this.centerY = initialCenter.y + dy;
            }
        });
        
        this.canvas.addEventListener('mouseup', () => {
            isDragging = false;
        });
        
        // Mouse wheel for zoom
        this.canvas.addEventListener('wheel', (e) => {
            e.preventDefault();
            
            const zoomFactor = e.deltaY > 0 ? 0.9 : 1.1;
            const newZoom = Math.max(0.1, Math.min(3, this.zoom * zoomFactor));
            
            if (newZoom !== this.zoom) {
                const rect = this.canvas.getBoundingClientRect();
                const mouseX = e.clientX - rect.left;
                const mouseY = e.clientY - rect.top;
                
                // Zoom towards mouse position
                this.centerX = mouseX - (mouseX - this.centerX) * (newZoom / this.zoom);
                this.centerY = mouseY - (mouseY - this.centerY) * (newZoom / this.zoom);
                
                this.zoom = newZoom;
            }
        });
        
        // Double-click to reset view
        this.canvas.addEventListener('dblclick', () => {
            this.resetView();
        });
    }

    setupD3Simulation() {
        // We'll use D3.js for force simulation
        this.simulation = d3.forceSimulation()
            .force('link', d3.forceLink().id(d => d.id).distance(100))
            .force('charge', d3.forceManyBody().strength(-300))
            .force('center', d3.forceCenter(0, 0))
            .force('collision', d3.forceCollide().radius(30));
        
        this.simulation.on('tick', () => {
            this.updateNodes();
        });
    }

    async loadDemoNetwork() {
        console.log('📡 Loading demo network data...');
        
        // Generate demo nodes
        const demoNodes = [
            { id: 'node-1', type: 'mobile', status: 'online', x: -200, y: -100, bandwidth: 100 },
            { id: 'node-2', type: 'laptop', status: 'online', x: 0, y: -150, bandwidth: 500 },
            { id: 'node-3', type: 'iot', status: 'online', x: 200, y: -100, bandwidth: 10 },
            { id: 'node-4', type: 'satellite', status: 'online', x: -100, y: 100, bandwidth: 1000 },
            { id: 'node-5', type: 'router', status: 'online', x: 100, y: 100, bandwidth: 100 },
            { id: 'node-6', type: 'mobile', status: 'degraded', x: -300, y: 50, bandwidth: 50 },
            { id: 'node-7', type: 'laptop', status: 'online', x: 300, y: 50, bandwidth: 300 },
            { id: 'node-8', type: 'iot', status: 'offline', x: 0, y: 200, bandwidth: 5 }
        ];
        
        const demoLinks = [
            { source: 'node-1', target: 'node-2', latency: 10, bandwidth: 50 },
            { source: 'node-2', target: 'node-3', latency: 15, bandwidth: 100 },
            { source: 'node-1', target: 'node-4', latency: 50, bandwidth: 200 },
            { source: 'node-2', target: 'node-5', latency: 8, bandwidth: 200 },
            { source: 'node-3', target: 'node-5', latency: 12, bandwidth: 50 },
            { source: 'node-4', target: 'node-6', latency: 25, bandwidth: 100 },
            { source: 'node-5', target: 'node-7', latency: 20, bandwidth: 150 },
            { source: 'node-2', target: 'node-7', latency: 30, bandwidth: 300 }
        ];
        
        // Add nodes
        demoNodes.forEach(node => {
            this.addNode(node);
        });
        
        // Add links
        demoLinks.forEach(link => {
            this.addLink(link.source, link.target, link);
        });
        
        // Update simulation
        this.updateSimulation();
        
        console.log(`✅ Loaded ${demoNodes.length} nodes and ${demoLinks.length} links`);
    }

    addNode(nodeData) {
        const node = {
            id: nodeData.id,
            type: nodeData.type || 'unknown',
            status: nodeData.status || 'offline',
            x: nodeData.x || 0,
            y: nodeData.y || 0,
            vx: nodeData.vx || 0,
            vy: nodeData.vy || 0,
            bandwidth: nodeData.bandwidth || 0,
            connections: [],
            lastSeen: Date.now(),
            data: nodeData
        };
        
        this.nodes.set(node.id, node);
        this.metrics.totalNodes++;
        
        if (node.status === 'online') {
            this.metrics.onlineNodes++;
            this.metrics.totalBandwidth += node.bandwidth;
        }
    }

    addLink(sourceId, targetId, linkData = {}) {
        if (!this.nodes.has(sourceId) || !this.nodes.has(targetId)) {
            return;
        }
        
        const link = {
            id: `${sourceId}-${targetId}`,
            source: sourceId,
            target: targetId,
            latency: linkData.latency || 0,
            bandwidth: linkData.bandwidth || 0,
            active: true,
            data: linkData
        };
        
        this.links.push(link);
        
        // Update node connection counts
        const sourceNode = this.nodes.get(sourceId);
        const targetNode = this.nodes.get(targetId);
        if (sourceNode) sourceNode.connections.push(targetId);
        if (targetNode) targetNode.connections.push(sourceId);
    }

    updateSimulation() {
        if (this.simulation) {
            this.simulation.nodes(Array.from(this.nodes.values()));
            this.simulation.force('link').links(this.links);
            this.simulation.alpha(0.3).restart();
        }
    }

    updateNodes() {
        // Force simulation will call this automatically
        this.requestDraw();
    }

    startAnimation() {
        if (this.isAnimating) return;
        
        this.isAnimating = true;
        this.animate();
    }

    stopAnimation() {
        this.isAnimating = false;
        if (this.animationFrame) {
            cancelAnimationFrame(this.animationFrame);
        }
    }

    animate() {
        if (!this.isAnimating) return;
        
        this.draw();
        this.animationFrame = requestAnimationFrame(() => this.animate());
    }

    requestDraw() {
        // Mark for redraw on next animation frame
        this.needsDraw = true;
    }

    draw() {
        if (!this.ctx || !this.canvas) return;
        
        // Clear canvas
        this.ctx.clearRect(0, 0, this.width, this.height);
        
        // Save context
        this.ctx.save();
        
        // Apply zoom and center
        this.ctx.translate(this.centerX, this.centerY);
        this.ctx.scale(this.zoom, this.zoom);
        
        // Draw links
        this.drawLinks();
        
        // Draw nodes
        this.drawNodes();
        
        // Draw selected node info
        if (this.selectedNode) {
            this.drawNodeInfo(this.selectedNode);
        }
        
        // Restore context
        this.ctx.restore();
        
        // Draw overlay UI
        this.drawOverlay();
    }

    drawLinks() {
        this.links.forEach(link => {
            const sourceNode = this.nodes.get(link.source);
            const targetNode = this.nodes.get(link.target);
            
            if (!sourceNode || !targetNode) return;
            
            this.ctx.beginPath();
            this.ctx.moveTo(sourceNode.x, sourceNode.y);
            this.ctx.lineTo(targetNode.x, targetNode.y);
            
            // Style based on link quality
            if (link.active) {
                const quality = this.calculateLinkQuality(link);
                this.ctx.strokeStyle = this.getLinkColor(quality);
                this.ctx.lineWidth = Math.max(1, quality * 3);
                this.ctx.setLineDash([]);
            } else {
                this.ctx.strokeStyle = '#333333';
                this.ctx.lineWidth = 1;
                this.ctx.setLineDash([5, 5]);
            }
            
            this.ctx.stroke();
            
            // Draw data flow animation
            this.drawDataFlow(link, sourceNode, targetNode);
        });
    }

    drawNodes() {
        this.nodes.forEach(node => {
            this.ctx.save();
            this.ctx.translate(node.x, node.y);
            
            // Node base
            const radius = this.getNodeRadius(node);
            this.ctx.fillStyle = this.getNodeColor(node.status);
            this.ctx.strokeStyle = '#000000';
            this.ctx.lineWidth = 2;
            
            this.ctx.beginPath();
            this.ctx.arc(0, 0, radius, 0, 2 * Math.PI);
            this.ctx.fill();
            this.ctx.stroke();
            
            // Node icon
            this.ctx.font = `${radius}px Arial`;
            this.ctx.textAlign = 'center';
            this.ctx.textBaseline = 'middle';
            this.ctx.fillStyle = this.getTextColor(node.status);
            this.ctx.fillText(this.getNodeIcon(node.type), 0, 0);
            
            // Status indicator
            if (node.status === 'online') {
                this.drawStatusIndicator(node);
            }
            
            this.ctx.restore();
        });
    }

    drawStatusIndicator(node) {
        const radius = this.getNodeRadius(node);
        const indicatorRadius = 3;
        const offset = radius + 8;
        
        this.ctx.save();
        this.ctx.translate(node.x, node.y);
        
        // Pulsing effect
        const time = Date.now() * 0.005;
        const pulse = 1 + Math.sin(time) * 0.3;
        const currentRadius = indicatorRadius * pulse;
        
        this.ctx.beginPath();
        this.ctx.arc(offset, 0, currentRadius, 0, 2 * Math.PI);
        this.ctx.fillStyle = '#00FFFF';
        this.ctx.fill();
        this.ctx.shadowBlur = 10;
        this.ctx.shadowColor = '#00FFFF';
        this.ctx.fill();
        
        this.ctx.restore();
    }

    drawDataFlow(link, source, target) {
        // Animate data packets flowing through links
        const time = Date.now() * 0.001;
        const progress = (time * 2) % 1; // 0 to 1
        
        const x = source.x + (target.x - source.x) * progress;
        const y = source.y + (target.y - source.y) * progress;
        
        this.ctx.save();
        this.ctx.beginPath();
        this.ctx.arc(x, y, 2, 0, 2 * Math.PI);
        this.ctx.fillStyle = '#00FFFF';
        this.ctx.shadowBlur = 5;
        this.ctx.shadowColor = '#00FFFF';
        this.ctx.fill();
        this.ctx.restore();
    }

    drawNodeInfo(node) {
        const screenX = this.centerX + node.x * this.zoom;
        const screenY = this.centerY + node.y * this.zoom;
        
        this.ctx.save();
        this.ctx.restore();
        
        // Draw tooltip (simplified)
        this.ctx.fillStyle = 'rgba(0, 0, 0, 0.8)';
        this.ctx.strokeStyle = '#00FFFF';
        this.ctx.lineWidth = 1;
        
        const tooltip = `${node.id}\nType: ${node.type}\nStatus: ${node.status}\nBandwidth: ${node.bandwidth} Mbps`;
        
        // This would be more sophisticated in a real implementation
        this.ctx.font = '12px monospace';
        this.ctx.fillText(node.id, screenX + 20, screenY - 20);
    }

    drawOverlay() {
        // Draw zoom controls
        this.ctx.save();
        this.ctx.font = '14px monospace';
        this.ctx.fillStyle = '#00FFFF';
        this.ctx.fillText(`Zoom: ${(this.zoom * 100).toFixed(0)}%`, 10, 20);
        this.ctx.fillText(`Nodes: ${this.nodes.size}`, 10, 40);
        this.ctx.fillText(`Links: ${this.links.length}`, 10, 60);
        this.ctx.restore();
    }

    getNodeRadius(node) {
        const baseRadius = node.type === 'satellite' ? 12 : 8;
        const bandwidthScale = Math.min(node.bandwidth / 1000, 1) * 4;
        return baseRadius + bandwidthScale;
    }

    getNodeColor(status) {
        switch (status) {
            case 'online': return '#10B981';
            case 'degraded': return '#F59E0B';
            case 'offline': return '#EF4444';
            default: return '#6B7280';
        }
    }

    getTextColor(status) {
        return status === 'offline' ? '#FFFFFF' : '#000000';
    }

    getNodeIcon(type) {
        const icons = {
            mobile: '📱',
            laptop: '💻',
            iot: '🔌',
            satellite: '🛰️',
            router: '📡',
            server: '🖥️'
        };
        return icons[type] || '📟';
    }

    calculateLinkQuality(link) {
        // Calculate link quality based on latency and bandwidth
        const latencyScore = Math.max(0, 1 - (link.latency || 0) / 100);
        const bandwidthScore = Math.min((link.bandwidth || 0) / 1000, 1);
        return (latencyScore + bandwidthScore) / 2;
    }

    getLinkColor(quality) {
        if (quality > 0.7) return '#10B981'; // Green
        if (quality > 0.4) return '#F59E0B'; // Orange
        return '#EF4444'; // Red
    }

    getNodeAt(x, y) {
        let closest = null;
        let minDistance = Infinity;
        
        this.nodes.forEach(node => {
            const distance = Math.sqrt(
                Math.pow(node.x - x, 2) + Math.pow(node.y - y, 2)
            );
            
            if (distance < this.getNodeRadius(node) + 5 && distance < minDistance) {
                minDistance = distance;
                closest = node;
            }
        });
        
        return closest;
    }

    selectNode(nodeId) {
        this.selectedNode = this.nodes.get(nodeId);
        this.requestDraw();
        
        // Emit node selected event
        document.dispatchEvent(new CustomEvent('network:node-selected', {
            detail: { nodeId, node: this.selectedNode }
        }));
    }

    resetView() {
        this.zoom = 1;
        this.centerX = this.width / 2;
        this.centerY = this.height / 2;
        this.requestDraw();
    }

    // Public API methods
    addNetworkNode(nodeData) {
        this.addNode(nodeData);
        this.updateSimulation();
        this.requestDraw();
    }

    removeNetworkNode(nodeId) {
        if (this.nodes.has(nodeId)) {
            this.nodes.delete(nodeId);
            this.links = this.links.filter(link => 
                link.source !== nodeId && link.target !== nodeId
            );
            this.metrics.totalNodes--;
            this.requestDraw();
        }
    }

    updateNodeStatus(nodeId, status) {
        const node = this.nodes.get(nodeId);
        if (node) {
            const wasOnline = node.status === 'online';
            node.status = status;
            node.lastSeen = Date.now();
            
            if (wasOnline && status !== 'online') {
                this.metrics.onlineNodes--;
                this.metrics.totalBandwidth -= node.bandwidth;
            } else if (!wasOnline && status === 'online') {
                this.metrics.onlineNodes++;
                this.metrics.totalBandwidth += node.bandwidth;
            }
            
            this.requestDraw();
        }
    }

    // Metrics API
    getMetrics() {
        return {
            ...this.metrics,
            averageLatency: this.calculateAverageLatency()
        };
    }

    calculateAverageLatency() {
        if (this.links.length === 0) return 0;
        
        const totalLatency = this.links.reduce((sum, link) => 
            sum + (link.latency || 0), 0
        );
        
        return totalLatency / this.links.length;
    }

    getLatencyData() {
        return this.links.map(link => link.latency || 0).slice(0, 20);
    }

    getHealthData() {
        const health = Array.from(this.nodes.values()).map(node => {
            switch (node.status) {
                case 'online': return 100;
                case 'degraded': return 50;
                case 'offline': return 0;
                default: return 0;
            }
        });
        return health.slice(0, 20);
    }

    // Cleanup
    destroy() {
        this.stopAnimation();
        if (this.simulation) {
            this.simulation.stop();
        }
        this.nodes.clear();
        this.links = [];
    }
}