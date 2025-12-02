#!/usr/bin/env python3
"""
Cloudless Internet - Monitoring Service
Network analytics and health monitoring
"""

import asyncio
import json
import uuid
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Set, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
import websockets
import aiofiles
import sqlite3
from pathlib import Path
import statistics
import numpy as np
from collections import defaultdict, deque

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MetricType(Enum):
    NETWORK = "network"
    STORAGE = "storage"
    MESSAGING = "messaging"
    AI = "ai"
    EMERGENCY = "emergency"
    SYSTEM = "system"

class AlertSeverity(Enum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"

@dataclass
class NetworkMetric:
    timestamp: datetime
    metric_name: str
    value: float
    unit: str
    node_id: str
    metadata: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'timestamp': self.timestamp.isoformat(),
            'metric_name': self.metric_name,
            'value': self.value,
            'unit': self.unit,
            'node_id': self.node_id,
            'metadata': self.metadata
        }

@dataclass
class Alert:
    id: str
    severity: AlertSeverity
    title: str
    description: str
    source: str
    created_at: datetime
    acknowledged: bool
    resolved: bool
    metadata: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            **asdict(self),
            'severity': self.severity.value,
            'created_at': self.created_at.isoformat()
        }

@dataclass
class PerformanceSnapshot:
    timestamp: datetime
    total_nodes: int
    online_nodes: int
    total_bandwidth: float
    average_latency: float
    network_uptime: float
    storage_utilization: float
    message_throughput: float
    ai_inference_rate: float
    emergency_events: int
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            **asdict(self),
            'timestamp': self.timestamp.isoformat()
        }

class MonitoringDatabase:
    """Database for monitoring and analytics data"""
    
    def __init__(self, db_path: str = "monitoring.db"):
        self.db_path = Path(db_path)
        self.init_database()
    
    def init_database(self):
        """Initialize database schema"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    metric_name TEXT NOT NULL,
                    value REAL NOT NULL,
                    unit TEXT NOT NULL,
                    node_id TEXT NOT NULL,
                    metadata TEXT NOT NULL
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS alerts (
                    id TEXT PRIMARY KEY,
                    severity TEXT NOT NULL,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL,
                    source TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    acknowledged BOOLEAN NOT NULL,
                    resolved BOOLEAN NOT NULL,
                    metadata TEXT NOT NULL
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS performance_snapshots (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    total_nodes INTEGER NOT NULL,
                    online_nodes INTEGER NOT NULL,
                    total_bandwidth REAL NOT NULL,
                    average_latency REAL NOT NULL,
                    network_uptime REAL NOT NULL,
                    storage_utilization REAL NOT NULL,
                    message_throughput REAL NOT NULL,
                    ai_inference_rate REAL NOT NULL,
                    emergency_events INTEGER NOT NULL
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS threshold_violations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    metric_name TEXT NOT NULL,
                    threshold_value REAL NOT NULL,
                    actual_value REAL NOT NULL,
                    violation_time TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    node_id TEXT NOT NULL
                )
            """)
            
            conn.commit()
    
    async def save_metric(self, metric: NetworkMetric):
        """Save network metric"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO metrics 
                (timestamp, metric_name, value, unit, node_id, metadata)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                metric.timestamp.isoformat(),
                metric.metric_name,
                metric.value,
                metric.unit,
                metric.node_id,
                json.dumps(metric.metadata)
            ))
            conn.commit()
    
    async def load_metrics(self, metric_name: str = None, start_time: datetime = None, 
                          end_time: datetime = None, limit: int = 1000) -> List[NetworkMetric]:
        """Load metrics from database"""
        metrics = []
        
        query = "SELECT * FROM metrics"
        params = []
        
        conditions = []
        if metric_name:
            conditions.append("metric_name = ?")
            params.append(metric_name)
        
        if start_time:
            conditions.append("timestamp >= ?")
            params.append(start_time.isoformat())
        
        if end_time:
            conditions.append("timestamp <= ?")
            params.append(end_time.isoformat())
        
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        
        query += " ORDER BY timestamp DESC LIMIT ?"
        params.append(limit)
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(query, params)
            for row in cursor.fetchall():
                metrics.append(NetworkMetric(
                    timestamp=datetime.fromisoformat(row[1]),
                    metric_name=row[2],
                    value=row[3],
                    unit=row[4],
                    node_id=row[5],
                    metadata=json.loads(row[6])
                ))
        
        return metrics
    
    async def save_alert(self, alert: Alert):
        """Save alert"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO alerts 
                (id, severity, title, description, source, created_at, acknowledged, resolved, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                alert.id,
                alert.severity.value,
                alert.title,
                alert.description,
                alert.source,
                alert.created_at.isoformat(),
                alert.acknowledged,
                alert.resolved,
                json.dumps(alert.metadata)
            ))
            conn.commit()
    
    async def load_alerts(self, severity: AlertSeverity = None, acknowledged: bool = None,
                         limit: int = 100) -> List[Alert]:
        """Load alerts from database"""
        alerts = []
        
        query = "SELECT * FROM alerts"
        conditions = []
        params = []
        
        if severity:
            conditions.append("severity = ?")
            params.append(severity.value)
        
        if acknowledged is not None:
            conditions.append("acknowledged = ?")
            params.append(acknowledged)
        
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        
        query += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(query, params)
            for row in cursor.fetchall():
                alerts.append(Alert(
                    id=row[0],
                    severity=AlertSeverity(row[1]),
                    title=row[2],
                    description=row[3],
                    source=row[4],
                    created_at=datetime.fromisoformat(row[5]),
                    acknowledged=bool(row[6]),
                    resolved=bool(row[7]),
                    metadata=json.loads(row[8])
                ))
        
        return alerts
    
    async def save_performance_snapshot(self, snapshot: PerformanceSnapshot):
        """Save performance snapshot"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO performance_snapshots 
                (timestamp, total_nodes, online_nodes, total_bandwidth, average_latency, 
                 network_uptime, storage_utilization, message_throughput, ai_inference_rate, 
                 emergency_events)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                snapshot.timestamp.isoformat(),
                snapshot.total_nodes,
                snapshot.online_nodes,
                snapshot.total_bandwidth,
                snapshot.average_latency,
                snapshot.network_uptime,
                snapshot.storage_utilization,
                snapshot.message_throughput,
                snapshot.ai_inference_rate,
                snapshot.emergency_events
            ))
            conn.commit()
    
    async def load_performance_snapshots(self, start_time: datetime = None,
                                        end_time: datetime = None, 
                                        limit: int = 100) -> List[PerformanceSnapshot]:
        """Load performance snapshots"""
        snapshots = []
        
        query = "SELECT * FROM performance_snapshots"
        params = []
        
        if start_time or end_time:
            conditions = []
            if start_time:
                conditions.append("timestamp >= ?")
                params.append(start_time.isoformat())
            if end_time:
                conditions.append("timestamp <= ?")
                params.append(end_time.isoformat())
            query += " WHERE " + " AND ".join(conditions)
        
        query += " ORDER BY timestamp DESC LIMIT ?"
        params.append(limit)
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(query, params)
            for row in cursor.fetchall():
                snapshots.append(PerformanceSnapshot(
                    timestamp=datetime.fromisoformat(row[1]),
                    total_nodes=row[2],
                    online_nodes=row[3],
                    total_bandwidth=row[4],
                    average_latency=row[5],
                    network_uptime=row[6],
                    storage_utilization=row[7],
                    message_throughput=row[8],
                    ai_inference_rate=row[9],
                    emergency_events=row[10]
                ))
        
        return snapshots

class ThresholdManager:
    """Manage monitoring thresholds and alerting"""
    
    def __init__(self):
        # Default thresholds for different metrics
        self.thresholds = {
            'network_latency': {'warning': 100, 'critical': 500},
            'network_uptime': {'warning': 95, 'critical': 90},
            'storage_utilization': {'warning': 80, 'critical': 95},
            'message_throughput': {'warning': 10, 'critical': 1},
            'node_connectivity': {'warning': 0.8, 'critical': 0.5},
            'bandwidth_utilization': {'warning': 0.9, 'critical': 0.95},
            'error_rate': {'warning': 0.05, 'critical': 0.1}
        }
        
        self.custom_thresholds = {}
    
    def set_threshold(self, metric_name: str, threshold_type: str, value: float):
        """Set custom threshold for a metric"""
        if metric_name not in self.custom_thresholds:
            self.custom_thresholds[metric_name] = {}
        self.custom_thresholds[metric_name][threshold_type] = value
    
    def get_threshold(self, metric_name: str, threshold_type: str) -> Optional[float]:
        """Get threshold for a metric"""
        # Check custom thresholds first
        if metric_name in self.custom_thresholds:
            return self.custom_thresholds[metric_name].get(threshold_type)
        
        # Fall back to defaults
        return self.thresholds.get(metric_name, {}).get(threshold_type)
    
    def evaluate_threshold(self, metric_name: str, value: float) -> Optional[AlertSeverity]:
        """Evaluate if metric violates thresholds"""
        warning_threshold = self.get_threshold(metric_name, 'warning')
        critical_threshold = self.get_threshold(metric_name, 'critical')
        
        if warning_threshold is None:
            return None
        
        # For "higher is better" metrics (like uptime), invert the comparison
        higher_is_better = metric_name in ['network_uptime', 'message_throughput', 'node_connectivity']
        
        if higher_is_better:
            if critical_threshold is not None and value <= critical_threshold:
                return AlertSeverity.CRITICAL
            if warning_threshold is not None and value <= warning_threshold:
                return AlertSeverity.WARNING
        else:
            if critical_threshold is not None and value >= critical_threshold:
                return AlertSeverity.CRITICAL
            if warning_threshold is not None and value >= warning_threshold:
                return AlertSeverity.WARNING
        
        return None

class AnalyticsEngine:
    """Analytics engine for processing monitoring data"""
    
    def __init__(self):
        self.metric_buffers = defaultdict(lambda: deque(maxlen=100))
    
    def add_metric(self, metric: NetworkMetric):
        """Add metric to analytics buffer"""
        self.metric_buffers[metric.metric_name].append(metric)
    
    def calculate_trend(self, metric_name: str, window_size: int = 10) -> Optional[str]:
        """Calculate trend for a metric"""
        if metric_name not in self.metric_buffers:
            return None
        
        values = [m.value for m in list(self.metric_buffers[metric_name])[-window_size:]]
        if len(values) < 3:
            return None
        
        # Calculate linear trend
        x = list(range(len(values)))
        y = values
        
        # Simple linear regression
        n = len(x)
        sum_x = sum(x)
        sum_y = sum(y)
        sum_xy = sum(xi * yi for xi, yi in zip(x, y))
        sum_x2 = sum(xi * xi for xi in x)
        
        slope = (n * sum_xy - sum_x * sum_y) / (n * sum_x2 - sum_x * sum_x)
        
        if abs(slope) < 0.01:
            return 'stable'
        elif slope > 0:
            return 'increasing'
        else:
            return 'decreasing'
    
    def detect_anomalies(self, metric_name: str, threshold: float = 2.0) -> List[NetworkMetric]:
        """Detect anomalous values using statistical methods"""
        if metric_name not in self.metric_buffers:
            return []
        
        values = [m.value for m in self.metric_buffers[metric_name]]
        if len(values) < 5:
            return []
        
        # Calculate mean and standard deviation
        mean = statistics.mean(values)
        std_dev = statistics.stdev(values)
        
        if std_dev == 0:
            return []
        
        # Find anomalies (values beyond threshold standard deviations)
        anomalies = []
        for metric in self.metric_buffers[metric_name]:
            z_score = abs(metric.value - mean) / std_dev
            if z_score > threshold:
                anomalies.append(metric)
        
        return anomalies
    
    def calculate_statistics(self, metric_name: str) -> Dict[str, float]:
        """Calculate statistical measures for a metric"""
        if metric_name not in self.metric_buffers:
            return {}
        
        values = [m.value for m in self.metric_buffers[metric_name]]
        if not values:
            return {}
        
        return {
            'count': len(values),
            'mean': statistics.mean(values),
            'median': statistics.median(values),
            'std_dev': statistics.stdev(values) if len(values) > 1 else 0,
            'min': min(values),
            'max': max(values),
            'p95': np.percentile(values, 95) if len(values) > 1 else values[0],
            'p99': np.percentile(values, 99) if len(values) > 1 else values[0]
        }

class MonitoringService:
    """Main monitoring and analytics service"""
    
    def __init__(self, db_path: str = "monitoring.db"):
        self.db = MonitoringDatabase(db_path)
        self.threshold_manager = ThresholdManager()
        self.analytics = AnalyticsEngine()
        
        # Connected clients
        self.connected_clients: Set[websockets.WebSocketServerProtocol] = set()
        
        # Alert management
        self.active_alerts: Dict[str, Alert] = {}
        self.alert_cooldowns: Dict[str, datetime] = {}
        
        # Metric collection
        self.metric_collectors = {}
        self.collection_interval = 30  # seconds
        
        # Performance tracking
        self.performance_history = deque(maxlen=100)
        
        # Load existing alerts
        asyncio.create_task(self.load_alerts())
        
        # Start monitoring tasks
        asyncio.create_task(self.start_collectors())
        asyncio.create_task(self.process_alerts())
        asyncio.create_task(self.generate_snapshots())
    
    async def load_alerts(self):
        """Load existing alerts from database"""
        try:
            alerts = await self.db.load_alerts(limit=100)
            for alert in alerts:
                if not alert.resolved:
                    self.active_alerts[alert.id] = alert
            logger.info(f"Loaded {len(self.active_alerts)} active alerts")
        except Exception as e:
            logger.error(f"Failed to load alerts: {e}")
    
    async def start_collectors(self):
        """Start metric collectors"""
        collectors = {
            'network_health': self.collect_network_metrics,
            'storage_metrics': self.collect_storage_metrics,
            'messaging_stats': self.collect_messaging_metrics,
            'ai_performance': self.collect_ai_metrics,
            'system_resources': self.collect_system_metrics
        }
        
        for name, collector in collectors.items():
            self.metric_collectors[name] = collector
            asyncio.create_task(self.run_collector(name, collector))
    
    async def run_collector(self, name: str, collector_func):
        """Run a specific metric collector"""
        while True:
            try:
                await collector_func()
                await asyncio.sleep(self.collection_interval)
            except Exception as e:
                logger.error(f"Collector {name} failed: {e}")
                await asyncio.sleep(self.collection_interval * 2)  # Backoff on failure
    
    async def collect_network_metrics(self):
        """Collect network health metrics"""
        try:
            # Simulate network metrics collection
            # In real implementation, would query network service
            
            metrics = [
                NetworkMetric(
                    timestamp=datetime.now(),
                    metric_name='network_latency',
                    value=np.random.normal(50, 10),  # ms
                    unit='milliseconds',
                    node_id='monitoring-node',
                    metadata={'measurement_type': 'average', 'sample_count': 100}
                ),
                NetworkMetric(
                    timestamp=datetime.now(),
                    metric_name='network_uptime',
                    value=np.random.normal(99.5, 0.5),  # percentage
                    unit='percentage',
                    node_id='monitoring-node',
                    metadata={'measurement_window': '24h'}
                ),
                NetworkMetric(
                    timestamp=datetime.now(),
                    metric_name='node_connectivity',
                    value=np.random.uniform(0.85, 0.95),  # ratio
                    unit='ratio',
                    node_id='monitoring-node',
                    metadata={'total_nodes': 10, 'connected_nodes': 9}
                ),
                NetworkMetric(
                    timestamp=datetime.now(),
                    metric_name='bandwidth_utilization',
                    value=np.random.uniform(0.3, 0.7),  # ratio
                    unit='ratio',
                    node_id='monitoring-node',
                    metadata={'available_bandwidth': 1000, 'used_bandwidth': 500}
                )
            ]
            
            for metric in metrics:
                await self.process_metric(metric)
            
        except Exception as e:
            logger.error(f"Network metrics collection failed: {e}")
    
    async def collect_storage_metrics(self):
        """Collect storage metrics"""
        try:
            # Simulate storage metrics collection
            metrics = [
                NetworkMetric(
                    timestamp=datetime.now(),
                    metric_name='storage_utilization',
                    value=np.random.uniform(0.4, 0.8),  # ratio
                    unit='ratio',
                    node_id='storage-node',
                    metadata={'total_capacity': 1024, 'used_space': 614, 'available_space': 410}
                ),
                NetworkMetric(
                    timestamp=datetime.now(),
                    metric_name='file_count',
                    value=np.random.randint(50, 200),
                    unit='count',
                    node_id='storage-node',
                    metadata={'stored_files': 150}
                ),
                NetworkMetric(
                    timestamp=datetime.now(),
                    metric_name='replication_health',
                    value=np.random.uniform(0.9, 1.0),  # ratio
                    unit='ratio',
                    node_id='storage-node',
                    metadata={'target_replicas': 3, 'actual_replicas': 2.8}
                )
            ]
            
            for metric in metrics:
                await self.process_metric(metric)
            
        except Exception as e:
            logger.error(f"Storage metrics collection failed: {e}")
    
    async def collect_messaging_metrics(self):
        """Collect messaging statistics"""
        try:
            metrics = [
                NetworkMetric(
                    timestamp=datetime.now(),
                    metric_name='message_throughput',
                    value=np.random.uniform(50, 200),  # messages per minute
                    unit='messages_per_minute',
                    node_id='messaging-node',
                    metadata={'sent': 120, 'received': 100, 'failed': 2}
                ),
                NetworkMetric(
                    timestamp=datetime.now(),
                    metric_name='message_latency',
                    value=np.random.normal(25, 5),  # ms
                    unit='milliseconds',
                    node_id='messaging-node',
                    metadata={'p50': 20, 'p95': 45, 'p99': 80}
                ),
                NetworkMetric(
                    timestamp=datetime.now(),
                    metric_name='encryption_overhead',
                    value=np.random.uniform(0.05, 0.15),  # ratio
                    unit='ratio',
                    node_id='messaging-node',
                    metadata={'plaintext_time': 10, 'encrypted_time': 12}
                )
            ]
            
            for metric in metrics:
                await self.process_metric(metric)
            
        except Exception as e:
            logger.error(f"Messaging metrics collection failed: {e}")
    
    async def collect_ai_metrics(self):
        """Collect AI performance metrics"""
        try:
            metrics = [
                NetworkMetric(
                    timestamp=datetime.now(),
                    metric_name='ai_inference_rate',
                    value=np.random.uniform(10, 50),  # inferences per second
                    unit='inferences_per_second',
                    node_id='ai-node',
                    metadata={'models_active': 3, 'total_requests': 25}
                ),
                NetworkMetric(
                    timestamp=datetime.now(),
                    metric_name='ai_model_accuracy',
                    value=np.random.uniform(0.85, 0.95),  # ratio
                    unit='ratio',
                    node_id='ai-node',
                    metadata={'test_accuracy': 0.92, 'production_accuracy': 0.89}
                ),
                NetworkMetric(
                    timestamp=datetime.now(),
                    metric_name='ai_inference_latency',
                    value=np.random.normal(150, 30),  # ms
                    unit='milliseconds',
                    node_id='ai-node',
                    metadata={'avg_latency': 150, 'p95_latency': 200}
                )
            ]
            
            for metric in metrics:
                await self.process_metric(metric)
            
        except Exception as e:
            logger.error(f"AI metrics collection failed: {e}")
    
    async def collect_system_metrics(self):
        """Collect system resource metrics"""
        try:
            metrics = [
                NetworkMetric(
                    timestamp=datetime.now(),
                    metric_name='cpu_utilization',
                    value=np.random.uniform(0.2, 0.8),  # ratio
                    unit='ratio',
                    node_id='system-node',
                    metadata={'cpu_cores': 4, 'load_average': 2.1}
                ),
                NetworkMetric(
                    timestamp=datetime.now(),
                    metric_name='memory_utilization',
                    value=np.random.uniform(0.3, 0.7),  # ratio
                    unit='ratio',
                    node_id='system-node',
                    metadata={'total_memory': 8192, 'used_memory': 4096}
                ),
                NetworkMetric(
                    timestamp=datetime.now(),
                    metric_name='disk_io',
                    value=np.random.uniform(0.1, 0.5),  # operations per second
                    unit='operations_per_second',
                    node_id='system-node',
                    metadata={'read_ops': 100, 'write_ops': 50}
                )
            ]
            
            for metric in metrics:
                await self.process_metric(metric)
            
        except Exception as e:
            logger.error(f"System metrics collection failed: {e}")
    
    async def process_metric(self, metric: NetworkMetric):
        """Process and store a metric"""
        try:
            # Add to analytics engine
            self.analytics.add_metric(metric)
            
            # Save to database
            await self.db.save_metric(metric)
            
            # Check thresholds
            await self.check_thresholds(metric)
            
            # Broadcast to connected clients
            await self.broadcast_metric(metric)
            
        except Exception as e:
            logger.error(f"Metric processing failed: {e}")
    
    async def check_thresholds(self, metric: NetworkMetric):
        """Check if metric violates thresholds"""
        severity = self.threshold_manager.evaluate_threshold(metric.metric_name, metric.value)
        
        if severity:
            await self.create_alert(metric, severity)
    
    async def create_alert(self, metric: NetworkMetric, severity: AlertSeverity):
        """Create an alert for threshold violation"""
        try:
            alert_id = f"{metric.metric_name}_{metric.node_id}_{int(metric.timestamp.timestamp())}"
            
            # Check cooldown period
            if alert_id in self.alert_cooldowns:
                cooldown_end = self.alert_cooldowns[alert_id]
                if datetime.now() < cooldown_end:
                    return  # Still in cooldown
            
            # Check if similar alert already exists
            for existing_alert in self.active_alerts.values():
                if (existing_alert.source == metric.metric_name and 
                    not existing_alert.resolved):
                    return  # Similar alert already active
            
            # Create new alert
            threshold_value = self.threshold_manager.get_threshold(metric.metric_name, severity.value)
            
            alert = Alert(
                id=alert_id,
                severity=severity,
                title=f"{severity.value.title()} {metric.metric_name.replace('_', ' ').title()}",
                description=f"Metric {metric.metric_name} is {severity.value} at {metric.value:.2f} {metric.unit}",
                source=metric.metric_name,
                created_at=datetime.now(),
                acknowledged=False,
                resolved=False,
                metadata={
                    'metric_name': metric.metric_name,
                    'metric_value': metric.value,
                    'threshold_value': threshold_value,
                    'unit': metric.unit,
                    'node_id': metric.node_id
                }
            )
            
            self.active_alerts[alert_id] = alert
            await self.db.save_alert(alert)
            
            # Set cooldown period
            cooldown_minutes = 15 if severity == AlertSeverity.WARNING else 5
            self.alert_cooldowns[alert_id] = datetime.now() + timedelta(minutes=cooldown_minutes)
            
            logger.warning(f"Alert created: {alert.title} - {alert.description}")
            
            # Broadcast alert
            await self.broadcast_alert(alert)
            
        except Exception as e:
            logger.error(f"Alert creation failed: {e}")
    
    async def process_alerts(self):
        """Process alert acknowledgments and resolutions"""
        while True:
            try:
                await asyncio.sleep(60)  # Check every minute
                
                # Check for resolved conditions
                resolved_alerts = []
                
                for alert_id, alert in list(self.active_alerts.items()):
                    # Check if alert condition is resolved
                    if await self.is_alert_resolved(alert):
                        alert.resolved = True
                        resolved_alerts.append(alert_id)
                        await self.db.save_alert(alert)
                        logger.info(f"Alert resolved: {alert.title}")
                        await self.broadcast_alert_resolution(alert)
                
                # Remove resolved alerts from active list
                for alert_id in resolved_alerts:
                    del self.active_alerts[alert_id]
                    self.alert_cooldowns.pop(alert_id, None)
                
            except Exception as e:
                logger.error(f"Alert processing failed: {e}")
    
    async def is_alert_resolved(self, alert: Alert) -> bool:
        """Check if an alert condition has been resolved"""
        try:
            # Get recent metrics for the source
            recent_metrics = await self.db.load_metrics(
                metric_name=alert.source,
                start_time=datetime.now() - timedelta(minutes=5),
                limit=10
            )
            
            if not recent_metrics:
                return False
            
            # Check if current values are within normal ranges
            current_value = recent_metrics[0].value  # Most recent
            threshold_value = alert.metadata.get('threshold_value')
            
            if threshold_value is None:
                return False
            
            # Get the opposite threshold (normal range)
            severity = alert.severity
            if severity == AlertSeverity.WARNING:
                normal_threshold = self.threshold_manager.get_threshold(alert.source, 'warning')
                if normal_threshold is not None:
                    # For metrics where higher is better (like uptime)
                    if alert.source in ['network_uptime', 'message_throughput', 'node_connectivity']:
                        return current_value > normal_threshold
                    else:
                        return current_value < normal_threshold
            
            return False
            
        except Exception as e:
            logger.error(f"Alert resolution check failed: {e}")
            return False
    
    async def generate_snapshots(self):
        """Generate performance snapshots periodically"""
        while True:
            try:
                await asyncio.sleep(300)  # Every 5 minutes
                
                # Collect current performance data
                snapshot = await self.create_performance_snapshot()
                
                # Save snapshot
                await self.db.save_performance_snapshot(snapshot)
                self.performance_history.append(snapshot)
                
                # Broadcast snapshot
                await self.broadcast_snapshot(snapshot)
                
            except Exception as e:
                logger.error(f"Snapshot generation failed: {e}")
    
    async def create_performance_snapshot(self) -> PerformanceSnapshot:
        """Create a performance snapshot"""
        try:
            # Get recent metrics for calculations
            recent_time = datetime.now() - timedelta(minutes=10)
            
            network_metrics = await self.db.load_metrics(
                metric_name='network_uptime',
                start_time=recent_time,
                limit=100
            )
            
            storage_metrics = await self.db.load_metrics(
                metric_name='storage_utilization',
                start_time=recent_time,
                limit=100
            )
            
            messaging_metrics = await self.db.load_metrics(
                metric_name='message_throughput',
                start_time=recent_time,
                limit=100
            )
            
            ai_metrics = await self.db.load_metrics(
                metric_name='ai_inference_rate',
                start_time=recent_time,
                limit=100
            )
            
            # Calculate aggregates
            network_uptime = statistics.mean([m.value for m in network_metrics]) if network_metrics else 99.0
            storage_utilization = statistics.mean([m.value for m in storage_metrics]) if storage_metrics else 0.5
            message_throughput = statistics.mean([m.value for m in messaging_metrics]) if messaging_metrics else 100.0
            ai_inference_rate = statistics.mean([m.value for m in ai_metrics]) if ai_metrics else 25.0
            
            # Simulated values for demonstration
            snapshot = PerformanceSnapshot(
                timestamp=datetime.now(),
                total_nodes=15,
                online_nodes=14,
                total_bandwidth=5000.0,
                average_latency=45.0,
                network_uptime=network_uptime,
                storage_utilization=storage_utilization * 100,  # Convert to percentage
                message_throughput=message_throughput,
                ai_inference_rate=ai_inference_rate,
                emergency_events=len([a for a in self.active_alerts.values() if a.severity == AlertSeverity.CRITICAL])
            )
            
            return snapshot
            
        except Exception as e:
            logger.error(f"Snapshot creation failed: {e}")
            # Return default snapshot
            return PerformanceSnapshot(
                timestamp=datetime.now(),
                total_nodes=10,
                online_nodes=9,
                total_bandwidth=1000.0,
                average_latency=50.0,
                network_uptime=95.0,
                storage_utilization=50.0,
                message_throughput=100.0,
                ai_inference_rate=25.0,
                emergency_events=0
            )
    
    async def get_analytics(self, metric_name: str = None, time_range: int = 3600) -> Dict[str, Any]:
        """Get analytics data for a metric or all metrics"""
        try:
            start_time = datetime.now() - timedelta(seconds=time_range)
            
            if metric_name:
                metrics = await self.db.load_metrics(
                    metric_name=metric_name,
                    start_time=start_time,
                    limit=1000
                )
                metrics_data = [m.to_dict() for m in metrics]
                
                # Add analytics
                self.analytics.add_metrics_batch(metrics)
                statistics_data = self.analytics.calculate_statistics(metric_name)
                trend = self.analytics.calculate_trend(metric_name)
                anomalies = self.analytics.detect_anomalies(metric_name)
                
                return {
                    'metric_name': metric_name,
                    'statistics': statistics_data,
                    'trend': trend,
                    'anomalies': [a.to_dict() for a in anomalies],
                    'data_points': len(metrics_data),
                    'time_range': time_range,
                    'metrics': metrics_data
                }
            else:
                # Return overview of all metrics
                metric_names = ['network_uptime', 'storage_utilization', 'message_throughput', 'ai_inference_rate']
                overview = {}
                
                for name in metric_names:
                    stats = self.analytics.calculate_statistics(name)
                    trend = self.analytics.calculate_trend(name)
                    overview[name] = {
                        'statistics': stats,
                        'trend': trend
                    }
                
                return {
                    'overview': overview,
                    'active_alerts': len(self.active_alerts),
                    'total_alerts': len(await self.db.load_alerts()),
                    'snapshot_count': len(self.performance_history)
                }
            
        except Exception as e:
            logger.error(f"Analytics retrieval failed: {e}")
            return {'error': str(e)}
    
    async def broadcast_metric(self, metric: NetworkMetric):
        """Broadcast metric to connected clients"""
        if not self.connected_clients:
            return
        
        message = {
            'type': 'metric',
            'data': metric.to_dict()
        }
        
        await self.broadcast_message(json.dumps(message))
    
    async def broadcast_alert(self, alert: Alert):
        """Broadcast alert to connected clients"""
        message = {
            'type': 'alert',
            'data': alert.to_dict()
        }
        
        await self.broadcast_message(json.dumps(message))
    
    async def broadcast_alert_resolution(self, alert: Alert):
        """Broadcast alert resolution"""
        message = {
            'type': 'alert_resolved',
            'data': alert.to_dict()
        }
        
        await self.broadcast_message(json.dumps(message))
    
    async def broadcast_snapshot(self, snapshot: PerformanceSnapshot):
        """Broadcast performance snapshot"""
        message = {
            'type': 'performance_snapshot',
            'data': snapshot.to_dict()
        }
        
        await self.broadcast_message(json.dumps(message))
    
    async def broadcast_message(self, message: str):
        """Broadcast message to all connected clients"""
        if not self.connected_clients:
            return
        
        disconnected = set()
        
        for client in self.connected_clients.copy():
            try:
                await client.send(message)
            except websockets.exceptions.ConnectionClosed:
                disconnected.add(client)
        
        self.connected_clients -= disconnected
    
    async def handle_websocket_client(self, websocket, path):
        """Handle WebSocket client connections"""
        try:
            self.connected_clients.add(websocket)
            logger.info(f"Monitoring client connected: {websocket.remote_address}")
            
            # Send current status
            await websocket.send(json.dumps({
                'type': 'initial_status',
                'active_alerts': len(self.active_alerts),
                'connected_clients': len(self.connected_clients)
            }))
            
            async for message in websocket:
                try:
                    data = json.loads(message)
                    message_type = data.get('type')
                    
                    if message_type == 'get_metrics':
                        metric_name = data.get('metric_name')
                        time_range = data.get('time_range', 3600)
                        analytics = await self.get_analytics(metric_name, time_range)
                        
                        await websocket.send(json.dumps({
                            'type': 'analytics_data',
                            'data': analytics
                        }))
                    
                    elif message_type == 'get_alerts':
                        severity = data.get('severity')
                        acknowledged = data.get('acknowledged')
                        alerts = await self.db.load_alerts(
                            severity=AlertSeverity(severity) if severity else None,
                            acknowledged=acknowledged,
                            limit=50
                        )
                        
                        await websocket.send(json.dumps({
                            'type': 'alerts_data',
                            'alerts': [alert.to_dict() for alert in alerts]
                        }))
                    
                    elif message_type == 'acknowledge_alert':
                        alert_id = data.get('alert_id')
                        if alert_id in self.active_alerts:
                            self.active_alerts[alert_id].acknowledged = True
                            await self.db.save_alert(self.active_alerts[alert_id])
                            
                            await websocket.send(json.dumps({
                                'type': 'alert_acknowledged',
                                'alert_id': alert_id
                            }))
                    
                    elif message_type == 'get_snapshots':
                        time_range = data.get('time_range', 3600)
                        start_time = datetime.now() - timedelta(seconds=time_range)
                        snapshots = await self.db.load_performance_snapshots(
                            start_time=start_time,
                            limit=50
                        )
                        
                        await websocket.send(json.dumps({
                            'type': 'snapshots_data',
                            'snapshots': [snap.to_dict() for snap in snapshots]
                        }))
                    
                    elif message_type == 'set_threshold':
                        metric_name = data.get('metric_name')
                        threshold_type = data.get('threshold_type')
                        value = data.get('value')
                        
                        self.threshold_manager.set_threshold(metric_name, threshold_type, float(value))
                        
                        await websocket.send(json.dumps({
                            'type': 'threshold_set',
                            'metric_name': metric_name,
                            'threshold_type': threshold_type,
                            'value': value
                        }))
                
                except json.JSONDecodeError:
                    logger.warning(f"Invalid JSON from monitoring client: {message}")
                except Exception as e:
                    logger.error(f"Error handling monitoring client message: {e}")
                    
        except Exception as e:
            logger.error(f"Monitoring WebSocket error: {e}")
        finally:
            self.connected_clients.discard(websocket)
            logger.info(f"Monitoring client disconnected: {websocket.remote_address}")
    
    async def start_server(self, host: str = "localhost", port: int = 8083):
        """Start the monitoring service WebSocket server"""
        try:
            logger.info(f"Starting Monitoring Service on {host}:{port}")
            async with websockets.serve(self.handle_websocket_client, host, port):
                logger.info("Monitoring Service started successfully")
                await asyncio.Future()  # Run forever
        except Exception as e:
            logger.error(f"Failed to start monitoring server: {e}")
            raise
    
    def get_service_stats(self) -> Dict[str, Any]:
        """Get service statistics"""
        return {
            'active_alerts': len(self.active_alerts),
            'connected_clients': len(self.connected_clients),
            'metric_collectors': len(self.metric_collectors),
            'collection_interval': self.collection_interval,
            'performance_snapshots': len(self.performance_history)
        }

# Main entry point
async def main():
    """Main function to run the monitoring service"""
    try:
        monitoring_service = MonitoringService()
        await monitoring_service.start_server()
    except KeyboardInterrupt:
        logger.info("Shutting down Monitoring Service...")
    except Exception as e:
        logger.error(f"Monitoring Service failed: {e}")
        raise

if __name__ == "__main__":
    asyncio.run(main())