#!/usr/bin/env python3
"""
Cloudless Internet - Network Service
Peer-to-peer networking and mesh routing
"""

import asyncio
import json
import uuid
import hashlib
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Set, Optional, Tuple, Any
from dataclasses import dataclass, asdict
from enum import Enum
import websockets
import aiofiles
import sqlite3
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class NodeType(Enum):
    MOBILE = "mobile"
    LAPTOP = "laptop"
    IOT = "iot"
    SATELLITE = "satellite"
    ROUTER = "router"

class NodeStatus(Enum):
    ONLINE = "online"
    OFFLINE = "offline"
    DEGRADED = "degraded"

class LinkType(Enum):
    WIFI = "wifi"
    BLUETOOTH = "bluetooth"
    SATELLITE = "satellite"
    LORA = "lora"
    CELLULAR = "cellular"

@dataclass
class DeviceNode:
    id: str
    type: NodeType
    status: NodeStatus
    ip: str
    location: Dict[str, float]
    capabilities: Dict[str, float]
    connections: List[str]
    last_seen: datetime
    metadata: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            **asdict(self),
            'type': self.type.value,
            'status': self.status.value,
            'last_seen': self.last_seen.isoformat()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'DeviceNode':
        data['type'] = NodeType(data['type'])
        data['status'] = NodeStatus(data['status'])
        data['last_seen'] = datetime.fromisoformat(data['last_seen'])
        return cls(**data)

@dataclass
class NetworkLink:
    id: str
    source: str
    target: str
    link_type: LinkType
    quality: float
    latency: float  # milliseconds
    bandwidth: float  # Mbps
    active: bool
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            **asdict(self),
            'link_type': self.link_type.value
        }

@dataclass
class RoutingTable:
    node_id: str
    routes: Dict[str, Dict[str, Any]]
    timestamp: datetime
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'node_id': self.node_id,
            'routes': self.routes,
            'timestamp': self.timestamp.isoformat()
        }

class NetworkDatabase:
    """Database for network topology and routing information"""
    
    def __init__(self, db_path: str = "network.db"):
        self.db_path = Path(db_path)
        self.init_database()
    
    def init_database(self):
        """Initialize database schema"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS nodes (
                    id TEXT PRIMARY KEY,
                    type TEXT NOT NULL,
                    status TEXT NOT NULL,
                    ip TEXT NOT NULL,
                    location TEXT NOT NULL,
                    capabilities TEXT NOT NULL,
                    connections TEXT NOT NULL,
                    last_seen TEXT NOT NULL,
                    metadata TEXT NOT NULL
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS links (
                    id TEXT PRIMARY KEY,
                    source TEXT NOT NULL,
                    target TEXT NOT NULL,
                    link_type TEXT NOT NULL,
                    quality REAL NOT NULL,
                    latency REAL NOT NULL,
                    bandwidth REAL NOT NULL,
                    active BOOLEAN NOT NULL,
                    FOREIGN KEY (source) REFERENCES nodes (id),
                    FOREIGN KEY (target) REFERENCES nodes (id)
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS routing_tables (
                    node_id TEXT PRIMARY KEY,
                    routes TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    FOREIGN KEY (node_id) REFERENCES nodes (id)
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS network_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    total_nodes INTEGER NOT NULL,
                    online_nodes INTEGER NOT NULL,
                    total_bandwidth REAL NOT NULL,
                    average_latency REAL NOT NULL,
                    uptime REAL NOT NULL
                )
            """)
            
            conn.commit()
    
    async def save_node(self, node: DeviceNode):
        """Save node to database"""
        async with aiofiles.open(self.db_path, 'rb') as f:
            pass  # Just to check if file is accessible
        
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO nodes 
                (id, type, status, ip, location, capabilities, connections, last_seen, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                node.id,
                node.type.value,
                node.status.value,
                node.ip,
                json.dumps(node.location),
                json.dumps(node.capabilities),
                json.dumps(node.connections),
                node.last_seen.isoformat(),
                json.dumps(node.metadata)
            ))
            conn.commit()
    
    async def load_nodes(self) -> List[DeviceNode]:
        """Load all nodes from database"""
        nodes = []
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("SELECT * FROM nodes")
            for row in cursor.fetchall():
                data = {
                    'id': row[0],
                    'type': row[1],
                    'status': row[2],
                    'ip': row[3],
                    'location': json.loads(row[4]),
                    'capabilities': json.loads(row[5]),
                    'connections': json.loads(row[6]),
                    'last_seen': row[7],
                    'metadata': json.loads(row[8])
                }
                nodes.append(DeviceNode.from_dict(data))
        return nodes
    
    async def save_link(self, link: NetworkLink):
        """Save network link to database"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO links 
                (id, source, target, link_type, quality, latency, bandwidth, active)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                link.id,
                link.source,
                link.target,
                link.link_type.value,
                link.quality,
                link.latency,
                link.bandwidth,
                link.active
            ))
            conn.commit()
    
    async def load_links(self) -> List[NetworkLink]:
        """Load all links from database"""
        links = []
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("SELECT * FROM links")
            for row in cursor.fetchall():
                links.append(NetworkLink(
                    id=row[0],
                    source=row[1],
                    target=row[2],
                    link_type=LinkType(row[3]),
                    quality=row[4],
                    latency=row[5],
                    bandwidth=row[6],
                    active=bool(row[7])
                ))
        return links
    
    async def save_routing_table(self, routing_table: RoutingTable):
        """Save routing table to database"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO routing_tables 
                (node_id, routes, timestamp)
                VALUES (?, ?, ?)
            """, (
                routing_table.node_id,
                json.dumps(routing_table.routes),
                routing_table.timestamp.isoformat()
            ))
            conn.commit()
    
    async def load_routing_tables(self) -> List[RoutingTable]:
        """Load all routing tables from database"""
        tables = []
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("SELECT * FROM routing_tables")
            for row in cursor.fetchall():
                tables.append(RoutingTable(
                    node_id=row[0],
                    routes=json.loads(row[1]),
                    timestamp=datetime.fromisoformat(row[2])
                ))
        return tables

class MeshRouting:
    """Mesh network routing algorithms"""
    
    @staticmethod
    def dijkstra_shortest_path(nodes: Dict[str, DeviceNode], links: List[NetworkLink], 
                              source: str, target: str) -> List[str]:
        """Find shortest path using Dijkstra's algorithm"""
        if source not in nodes or target not in nodes:
            return []
        
        # Build adjacency list
        adjacency = {}
        for node_id in nodes:
            adjacency[node_id] = []
        
        for link in links:
            if link.active:
                weight = link.latency or 1
                adjacency[link.source].append((link.target, weight))
                adjacency[link.target].append((link.source, weight))
        
        # Dijkstra's algorithm
        distances = {node_id: float('inf') for node_id in nodes}
        distances[source] = 0
        previous = {node_id: None for node_id in nodes}
        unvisited = set(nodes.keys())
        
        while unvisited:
            # Find node with minimum distance
            current = min(unvisited, key=lambda n: distances[n])
            unvisited.remove(current)
            
            if current == target:
                break
            
            # Update distances to neighbors
            for neighbor, weight in adjacency[current]:
                if neighbor in unvisited:
                    new_distance = distances[current] + weight
                    if new_distance < distances[neighbor]:
                        distances[neighbor] = new_distance
                        previous[neighbor] = current
        
        # Reconstruct path
        path = []
        current = target
        while current is not None:
            path.append(current)
            current = previous[current]
        path.reverse()
        
        return path if path[0] == source else []
    
    @staticmethod
    def calculate_network_metrics(nodes: Dict[str, DeviceNode], 
                                 links: List[NetworkLink]) -> Dict[str, float]:
        """Calculate network-wide metrics"""
        if not nodes:
            return {}
        
        online_nodes = [n for n in nodes.values() if n.status == NodeStatus.ONLINE]
        total_bandwidth = sum(node.capabilities.get('bandwidth', 0) for node in online_nodes)
        
        active_links = [link for link in links if link.active]
        avg_latency = sum(link.latency for link in active_links) / len(active_links) if active_links else 0
        
        # Calculate connectivity (percentage of nodes that can reach others)
        connected_nodes = 0
        for node in nodes.values():
            if node.status == NodeStatus.ONLINE:
                reachable = 0
                for target in nodes.values():
                    if target.status == NodeStatus.ONLINE and target.id != node.id:
                        path = MeshRouting.dijkstra_shortest_path(nodes, links, node.id, target.id)
                        if path:
                            reachable += 1
                
                if reachable > 0:
                    connected_nodes += 1
        
        connectivity = (connected_nodes / len([n for n in nodes.values() if n.status == NodeStatus.ONLINE])) * 100
        
        # Calculate uptime (simplified - based on last seen)
        now = datetime.now()
        total_uptime = 0
        for node in nodes.values():
            if node.status == NodeStatus.ONLINE:
                total_uptime += 100
            else:
                time_diff = (now - node.last_seen).total_seconds()
                if time_diff < 300:  # 5 minutes
                    total_uptime += 80
                elif time_diff < 900:  # 15 minutes
                    total_uptime += 50
        
        uptime = total_uptime / len(nodes) if nodes else 0
        
        return {
            'total_nodes': len(nodes),
            'online_nodes': len(online_nodes),
            'total_bandwidth': total_bandwidth,
            'average_latency': avg_latency,
            'connectivity': connectivity,
            'uptime': uptime
        }
    
    @staticmethod
    def optimize_topology(nodes: Dict[str, DeviceNode], 
                         links: List[NetworkLink]) -> List[NetworkLink]:
        """Optimize network topology for better performance"""
        # Remove redundant or poor-quality links
        optimized_links = []
        link_scores = {}
        
        for link in links:
            if not link.active:
                continue
            
            # Calculate link score (higher is better)
            quality_score = link.quality
            latency_score = max(0, 100 - link.latency)
            bandwidth_score = min(100, link.bandwidth / 10)  # Normalize bandwidth
            
            score = (quality_score + latency_score + bandwidth_score) / 3
            link_scores[link.id] = score
        
        # Sort links by score and keep top performers
        sorted_links = sorted(links, key=lambda l: link_scores.get(l.id, 0), reverse=True)
        
        # Keep links that provide unique connectivity
        node_connections = {}
        for link in sorted_links:
            if link.source not in node_connections:
                node_connections[link.source] = set()
            if link.target not in node_connections:
                node_connections[link.target] = set()
            
            # Check if this link provides new connectivity
            if (link.target not in node_connections[link.source] and 
                link.source not in node_connections[link.target]):
                optimized_links.append(link)
                node_connections[link.source].add(link.target)
                node_connections[link.target].add(link.source)
        
        return optimized_links

class NetworkService:
    """Main network service for Cloudless Internet"""
    
    def __init__(self, db_path: str = "network.db"):
        self.db = NetworkDatabase(db_path)
        self.nodes: Dict[str, DeviceNode] = {}
        self.links: List[NetworkLink] = []
        self.routing_tables: Dict[str, RoutingTable] = {}
        self.connected_websockets: Set[websockets.WebSocketServerProtocol] = set()
        
        # Load existing data
        asyncio.create_task(self.load_network_state())
        
        # Start background tasks
        asyncio.create_task(self.periodic_health_check())
        asyncio.create_task(self.periodic_metrics_collection())
    
    async def load_network_state(self):
        """Load network state from database"""
        try:
            nodes = await self.db.load_nodes()
            links = await self.db.load_links()
            routing_tables = await self.db.load_routing_tables()
            
            self.nodes = {node.id: node for node in nodes}
            self.links = links
            self.routing_tables = {rt.node_id: rt for rt in routing_tables}
            
            logger.info(f"Loaded {len(self.nodes)} nodes, {len(self.links)} links")
            
        except Exception as e:
            logger.error(f"Failed to load network state: {e}")
            # Initialize with demo data
            await self.initialize_demo_network()
    
    async def initialize_demo_network(self):
        """Initialize with demo network data"""
        demo_nodes = [
            DeviceNode(
                id="node-1",
                type=NodeType.MOBILE,
                status=NodeStatus.ONLINE,
                ip="192.168.1.101",
                location={"lat": 40.7128, "lng": -74.0060},
                capabilities={"bandwidth": 100, "storage": 32, "compute": 2},
                connections=[],
                last_seen=datetime.now(),
                metadata={"device": "iPhone", "os": "iOS"}
            ),
            DeviceNode(
                id="node-2",
                type=NodeType.LAPTOP,
                status=NodeStatus.ONLINE,
                ip="192.168.1.102",
                location={"lat": 40.7589, "lng": -73.9851},
                capabilities={"bandwidth": 500, "storage": 512, "compute": 8},
                connections=[],
                last_seen=datetime.now(),
                metadata={"device": "MacBook Pro", "os": "macOS"}
            ),
            DeviceNode(
                id="node-3",
                type=NodeType.IOT,
                status=NodeStatus.ONLINE,
                ip="192.168.1.103",
                location={"lat": 40.7505, "lng": -73.9934},
                capabilities={"bandwidth": 10, "storage": 4, "compute": 0.5},
                connections=[],
                last_seen=datetime.now(),
                metadata={"device": "Smart Sensor", "type": "environmental"}
            ),
            DeviceNode(
                id="sat-1",
                type=NodeType.SATELLITE,
                status=NodeStatus.ONLINE,
                ip="10.0.0.1",
                location={"lat": 0, "lng": 0, "altitude": 550},
                capabilities={"bandwidth": 1000, "storage": 10240, "compute": 32},
                connections=[],
                last_seen=datetime.now(),
                metadata={"satellite": "LEO-Alpha", "operator": "Cloudless"}
            )
        ]
        
        demo_links = [
            NetworkLink("link-1", "node-1", "node-2", LinkType.WIFI, 0.9, 15, 100, True),
            NetworkLink("link-2", "node-2", "node-3", LinkType.BLUETOOTH, 0.7, 25, 50, True),
            NetworkLink("link-3", "node-1", "sat-1", LinkType.SATELLITE, 0.8, 45, 200, True),
            NetworkLink("link-4", "node-3", "sat-1", LinkType.SATELLITE, 0.6, 50, 100, True)
        ]
        
        for node in demo_nodes:
            self.nodes[node.id] = node
            await self.db.save_node(node)
        
        for link in demo_links:
            self.links.append(link)
            await self.db.save_link(link)
        
        logger.info("Initialized demo network with 4 nodes and 4 links")
    
    async def register_node(self, node_data: Dict[str, Any]) -> str:
        """Register a new node in the network"""
        try:
            # Generate node ID if not provided
            node_id = node_data.get('id') or f"node-{uuid.uuid4().hex[:8]}"
            
            node = DeviceNode(
                id=node_id,
                type=NodeType(node_data.get('type', 'laptop')),
                status=NodeStatus(node_data.get('status', 'online')),
                ip=node_data.get('ip', '0.0.0.0'),
                location=node_data.get('location', {}),
                capabilities=node_data.get('capabilities', {}),
                connections=node_data.get('connections', []),
                last_seen=datetime.now(),
                metadata=node_data.get('metadata', {})
            )
            
            self.nodes[node_id] = node
            await self.db.save_node(node)
            
            logger.info(f"Registered new node: {node_id}")
            
            # Broadcast new node to connected clients
            await self.broadcast_message({
                'type': 'node_joined',
                'node': node.to_dict()
            })
            
            return node_id
            
        except Exception as e:
            logger.error(f"Failed to register node: {e}")
            raise
    
    async def update_node_status(self, node_id: str, status: NodeStatus):
        """Update node status"""
        if node_id in self.nodes:
            self.nodes[node_id].status = status
            self.nodes[node_id].last_seen = datetime.now()
            await self.db.save_node(self.nodes[node_id])
            
            # Broadcast status update
            await self.broadcast_message({
                'type': 'node_status_updated',
                'node_id': node_id,
                'status': status.value,
                'timestamp': datetime.now().isoformat()
            })
    
    async def create_link(self, source_id: str, target_id: str, link_data: Dict[str, Any]) -> str:
        """Create a new network link"""
        try:
            if source_id not in self.nodes or target_id not in self.nodes:
                raise ValueError("Source or target node not found")
            
            link_id = f"link-{uuid.uuid4().hex[:8]}"
            
            link = NetworkLink(
                id=link_id,
                source=source_id,
                target=target_id,
                link_type=LinkType(link_data.get('type', 'wifi')),
                quality=link_data.get('quality', 1.0),
                latency=link_data.get('latency', 0),
                bandwidth=link_data.get('bandwidth', 0),
                active=link_data.get('active', True)
            )
            
            self.links.append(link)
            await self.db.save_link(link)
            
            # Update node connections
            self.nodes[source_id].connections.append(target_id)
            self.nodes[target_id].connections.append(source_id)
            await self.db.save_node(self.nodes[source_id])
            await self.db.save_node(self.nodes[target_id])
            
            logger.info(f"Created link: {source_id} -> {target_id}")
            
            # Broadcast new link
            await self.broadcast_message({
                'type': 'link_created',
                'link': asdict(link)
            })
            
            return link_id
            
        except Exception as e:
            logger.error(f"Failed to create link: {e}")
            raise
    
    async def find_route(self, source: str, target: str) -> List[str]:
        """Find route between two nodes"""
        try:
            path = MeshRouting.dijkstra_shortest_path(self.nodes, self.links, source, target)
            return path
        except Exception as e:
            logger.error(f"Failed to find route: {e}")
            return []
    
    async def optimize_network(self) -> Dict[str, Any]:
        """Optimize network topology"""
        try:
            original_link_count = len(self.links)
            optimized_links = MeshRouting.optimize_topology(self.nodes, self.links)
            
            # Update routing tables
            for node_id in self.nodes:
                routes = await self.calculate_routing_table(node_id)
                routing_table = RoutingTable(
                    node_id=node_id,
                    routes=routes,
                    timestamp=datetime.now()
                )
                self.routing_tables[node_id] = routing_table
                await self.db.save_routing_table(routing_table)
            
            optimization_result = {
                'original_links': original_link_count,
                'optimized_links': len(optimized_links),
                'links_removed': original_link_count - len(optimized_links),
                'optimization_ratio': len(optimized_links) / original_link_count if original_link_count > 0 else 0
            }
            
            logger.info(f"Network optimized: {optimization_result}")
            return optimization_result
            
        except Exception as e:
            logger.error(f"Network optimization failed: {e}")
            raise
    
    async def calculate_routing_table(self, node_id: str) -> Dict[str, Dict[str, Any]]:
        """Calculate routing table for a specific node"""
        routes = {}
        target_nodes = [nid for nid in self.nodes.keys() if nid != node_id]
        
        for target in target_nodes:
            path = await self.find_route(node_id, target)
            if path:
                next_hop = path[1] if len(path) > 1 else target
                routes[target] = {
                    'next_hop': next_hop,
                    'path': path,
                    'cost': len(path) - 1,  # Number of hops
                    'latency': sum(self.get_link_latency(node_id, hop) for hop in path[:-1])
                }
        
        return routes
    
    def get_link_latency(self, source: str, target: str) -> float:
        """Get latency between two directly connected nodes"""
        for link in self.links:
            if ((link.source == source and link.target == target) or
                (link.source == target and link.target == source)):
                return link.latency
        return float('inf')  # No direct link
    
    async def get_network_metrics(self) -> Dict[str, Any]:
        """Get current network metrics"""
        try:
            metrics = MeshRouting.calculate_network_metrics(self.nodes, self.links)
            metrics['timestamp'] = datetime.now().isoformat()
            metrics['links'] = len(self.links)
            metrics['nodes'] = len(self.nodes)
            return metrics
        except Exception as e:
            logger.error(f"Failed to get network metrics: {e}")
            return {}
    
    async def periodic_health_check(self):
        """Periodic health check of network nodes"""
        while True:
            try:
                await asyncio.sleep(60)  # Check every minute
                
                now = datetime.now()
                nodes_to_update = []
                
                for node_id, node in self.nodes.items():
                    time_diff = (now - node.last_seen).total_seconds()
                    
                    if time_diff > 300:  # 5 minutes without heartbeat
                        if node.status == NodeStatus.ONLINE:
                            nodes_to_update.append((node_id, NodeStatus.DEGRADED))
                    elif time_diff > 900:  # 15 minutes
                        if node.status in [NodeStatus.ONLINE, NodeStatus.DEGRADED]:
                            nodes_to_update.append((node_id, NodeStatus.OFFLINE))
                
                # Update statuses
                for node_id, status in nodes_to_update:
                    await self.update_node_status(node_id, status)
                    logger.info(f"Updated node {node_id} status to {status.value}")
                
            except Exception as e:
                logger.error(f"Health check failed: {e}")
    
    async def periodic_metrics_collection(self):
        """Periodically collect and store network metrics"""
        while True:
            try:
                await asyncio.sleep(300)  # Collect every 5 minutes
                
                metrics = await self.get_network_metrics()
                
                # Store metrics in database
                with sqlite3.connect(self.db.db_path) as conn:
                    conn.execute("""
                        INSERT INTO network_metrics 
                        (timestamp, total_nodes, online_nodes, total_bandwidth, average_latency, uptime)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (
                        datetime.now().isoformat(),
                        metrics.get('total_nodes', 0),
                        metrics.get('online_nodes', 0),
                        metrics.get('total_bandwidth', 0),
                        metrics.get('average_latency', 0),
                        metrics.get('uptime', 0)
                    ))
                    conn.commit()
                
            except Exception as e:
                logger.error(f"Metrics collection failed: {e}")
    
    async def broadcast_message(self, message: Dict[str, Any]):
        """Broadcast message to all connected WebSocket clients"""
        if not self.connected_websockets:
            return
        
        message_json = json.dumps(message)
        disconnected = set()
        
        for websocket in self.connected_websockets.copy():
            try:
                await websocket.send(message_json)
            except websockets.exceptions.ConnectionClosed:
                disconnected.add(websocket)
        
        # Remove disconnected clients
        self.connected_websockets -= disconnected
    
    async def handle_websocket_client(self, websocket, path):
        """Handle new WebSocket client connection"""
        try:
            self.connected_websockets.add(websocket)
            logger.info(f"Client connected: {websocket.remote_address}")
            
            # Send current network state
            await websocket.send(json.dumps({
                'type': 'network_state',
                'nodes': {nid: node.to_dict() for nid, node in self.nodes.items()},
                'links': [asdict(link) for link in self.links],
                'metrics': await self.get_network_metrics()
            }))
            
            async for message in websocket:
                try:
                    data = json.loads(message)
                    await self.handle_client_message(websocket, data)
                except json.JSONDecodeError:
                    logger.warning(f"Invalid JSON from client: {message}")
                except Exception as e:
                    logger.error(f"Error handling client message: {e}")
        
        except Exception as e:
            logger.error(f"WebSocket error: {e}")
        finally:
            self.connected_websockets.discard(websocket)
            logger.info(f"Client disconnected: {websocket.remote_address}")
    
    async def handle_client_message(self, websocket, data: Dict[str, Any]):
        """Handle message from WebSocket client"""
        message_type = data.get('type')
        
        try:
            if message_type == 'register_node':
                node_id = await self.register_node(data.get('node_data', {}))
                await websocket.send(json.dumps({
                    'type': 'node_registered',
                    'node_id': node_id
                }))
            
            elif message_type == 'update_status':
                node_id = data.get('node_id')
                status = NodeStatus(data.get('status'))
                await self.update_node_status(node_id, status)
            
            elif message_type == 'create_link':
                source_id = data.get('source_id')
                target_id = data.get('target_id')
                link_data = data.get('link_data', {})
                link_id = await self.create_link(source_id, target_id, link_data)
                await websocket.send(json.dumps({
                    'type': 'link_created',
                    'link_id': link_id
                }))
            
            elif message_type == 'find_route':
                source = data.get('source')
                target = data.get('target')
                path = await self.find_route(source, target)
                await websocket.send(json.dumps({
                    'type': 'route_found',
                    'path': path
                }))
            
            elif message_type == 'get_metrics':
                metrics = await self.get_network_metrics()
                await websocket.send(json.dumps({
                    'type': 'metrics',
                    'metrics': metrics
                }))
            
            elif message_type == 'optimize_network':
                result = await self.optimize_network()
                await websocket.send(json.dumps({
                    'type': 'optimization_complete',
                    'result': result
                }))
            
        except Exception as e:
            logger.error(f"Error handling {message_type}: {e}")
            await websocket.send(json.dumps({
                'type': 'error',
                'message': str(e)
            }))
    
    async def start_server(self, host: str = "localhost", port: int = 8080):
        """Start the network service WebSocket server"""
        try:
            logger.info(f"Starting Network Service on {host}:{port}")
            async with websockets.serve(self.handle_websocket_client, host, port):
                logger.info("Network Service started successfully")
                await asyncio.Future()  # Run forever
        except Exception as e:
            logger.error(f"Failed to start server: {e}")
            raise

# Main entry point
async def main():
    """Main function to run the network service"""
    try:
        network_service = NetworkService()
        await network_service.start_server()
    except KeyboardInterrupt:
        logger.info("Shutting down Network Service...")
    except Exception as e:
        logger.error(f"Network Service failed: {e}")
        raise

if __name__ == "__main__":
    asyncio.run(main())