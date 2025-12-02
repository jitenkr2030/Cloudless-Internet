#!/usr/bin/env python3
"""
Cloudless Internet - P2P Service
Peer-to-peer communication and messaging
"""

import asyncio
import json
import uuid
import hashlib
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Set, Optional, Any, Callable
from dataclasses import dataclass, asdict
from enum import Enum
import websockets
import aiofiles
import sqlite3
from pathlib import Path
import base64
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import os

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MessageType(Enum):
    TEXT = "text"
    FILE = "file"
    VOICE = "voice"
    VIDEO = "video"
    SYSTEM = "system"
    BROADCAST = "broadcast"

class EncryptionMethod(Enum):
    NONE = "none"
    AES256 = "aes256"
    RSA = "rsa"
    E2E = "e2e"

@dataclass
class Identity:
    did: str
    public_key: str
    encrypted_private_key: str
    profile: Dict[str, Any]
    connections: List[str]
    reputation: float
    last_updated: datetime
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            **asdict(self),
            'last_updated': self.last_updated.isoformat()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Identity':
        data['last_updated'] = datetime.fromisoformat(data['last_updated'])
        return cls(**data)

@dataclass
class P2PMessage:
    id: str
    from_did: str
    to_did: str
    message_type: MessageType
    content: str
    timestamp: datetime
    encrypted: bool
    encryption_method: EncryptionMethod
    signature: Optional[str] = None
    reply_to: Optional[str] = None
    attachments: List[Dict[str, Any]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            **asdict(self),
            'message_type': self.message_type.value,
            'encryption_method': self.encryption_method.value,
            'timestamp': self.timestamp.isoformat()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'P2PMessage':
        data['message_type'] = MessageType(data['message_type'])
        data['encryption_method'] = EncryptionMethod(data['encryption_method'])
        data['timestamp'] = datetime.fromisoformat(data['timestamp'])
        return cls(**data)

class CRDTOperation:
    """Conflict-free replicated data type operations for messages"""
    
    def __init__(self):
        self.operations = []
        self.vector_clock = {}
    
    def generate_operation(self, operation_type: str, data: Dict[str, Any], node_id: str) -> Dict[str, Any]:
        """Generate a CRDT operation"""
        op_id = str(uuid.uuid4())
        timestamp = datetime.now()
        
        # Update vector clock
        if node_id not in self.vector_clock:
            self.vector_clock[node_id] = 0
        self.vector_clock[node_id] += 1
        
        operation = {
            'id': op_id,
            'type': operation_type,
            'data': data,
            'timestamp': timestamp.isoformat(),
            'node_id': node_id,
            'vector_clock': self.vector_clock.copy()
        }
        
        self.operations.append(operation)
        return operation
    
    def merge_operations(self, other_ops: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Merge operations from other nodes"""
        merged = self.operations.copy()
        
        for op in other_ops:
            # Check if operation is newer than existing ones
            if not self.is_duplicate(op):
                merged.append(op)
                self.merge_vector_clocks(op.get('vector_clock', {}))
        
        # Sort by timestamp and vector clock
        merged.sort(key=lambda x: (x['timestamp'], x.get('vector_clock', {}).get(x['node_id'], 0)))
        return merged
    
    def is_duplicate(self, operation: Dict[str, Any]) -> bool:
        """Check if operation already exists"""
        return any(op['id'] == operation['id'] for op in self.operations)
    
    def merge_vector_clocks(self, other_clock: Dict[str, int]):
        """Merge vector clocks from other nodes"""
        for node_id, timestamp in other_clock.items():
            if node_id not in self.vector_clock or timestamp > self.vector_clock[node_id]:
                self.vector_clock[node_id] = timestamp

class P2PDatabase:
    """Database for P2P communication data"""
    
    def __init__(self, db_path: str = "p2p.db"):
        self.db_path = Path(db_path)
        self.init_database()
    
    def init_database(self):
        """Initialize database schema"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS identities (
                    did TEXT PRIMARY KEY,
                    public_key TEXT NOT NULL,
                    encrypted_private_key TEXT NOT NULL,
                    profile TEXT NOT NULL,
                    connections TEXT NOT NULL,
                    reputation REAL NOT NULL,
                    last_updated TEXT NOT NULL
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS messages (
                    id TEXT PRIMARY KEY,
                    from_did TEXT NOT NULL,
                    to_did TEXT NOT NULL,
                    message_type TEXT NOT NULL,
                    content TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    encrypted BOOLEAN NOT NULL,
                    encryption_method TEXT NOT NULL,
                    signature TEXT,
                    reply_to TEXT,
                    attachments TEXT
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS crdt_operations (
                    id TEXT PRIMARY KEY,
                    type TEXT NOT NULL,
                    data TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    node_id TEXT NOT NULL,
                    vector_clock TEXT NOT NULL
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS message_queues (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    recipient_did TEXT NOT NULL,
                    message_id TEXT NOT NULL,
                    priority INTEGER NOT NULL,
                    retry_count INTEGER NOT NULL,
                    created_at TEXT NOT NULL,
                    next_retry TEXT
                )
            """)
            
            conn.commit()
    
    async def save_identity(self, identity: Identity):
        """Save identity to database"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO identities 
                (did, public_key, encrypted_private_key, profile, connections, reputation, last_updated)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                identity.did,
                identity.public_key,
                identity.encrypted_private_key,
                json.dumps(identity.profile),
                json.dumps(identity.connections),
                identity.reputation,
                identity.last_updated.isoformat()
            ))
            conn.commit()
    
    async def load_identities(self) -> List[Identity]:
        """Load all identities from database"""
        identities = []
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("SELECT * FROM identities")
            for row in cursor.fetchall():
                data = {
                    'did': row[0],
                    'public_key': row[1],
                    'encrypted_private_key': row[2],
                    'profile': json.loads(row[3]),
                    'connections': json.loads(row[4]),
                    'reputation': row[5],
                    'last_updated': row[6]
                }
                identities.append(Identity.from_dict(data))
        return identities
    
    async def save_message(self, message: P2PMessage):
        """Save message to database"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO messages 
                (id, from_did, to_did, message_type, content, timestamp, encrypted, encryption_method, 
                 signature, reply_to, attachments)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                message.id,
                message.from_did,
                message.to_did,
                message.message_type.value,
                message.content,
                message.timestamp.isoformat(),
                message.encrypted,
                message.encryption_method.value,
                message.signature,
                message.reply_to,
                json.dumps(message.attachments) if message.attachments else None
            ))
            conn.commit()
    
    async def load_messages(self, limit: int = 1000) -> List[P2PMessage]:
        """Load messages from database"""
        messages = []
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT * FROM messages ORDER BY timestamp DESC LIMIT ?
            """, (limit,))
            
            for row in cursor.fetchall():
                data = {
                    'id': row[0],
                    'from_did': row[1],
                    'to_did': row[2],
                    'message_type': row[3],
                    'content': row[4],
                    'timestamp': row[5],
                    'encrypted': bool(row[6]),
                    'encryption_method': row[7],
                    'signature': row[8],
                    'reply_to': row[9],
                    'attachments': json.loads(row[10]) if row[10] else None
                }
                messages.append(P2PMessage.from_dict(data))
        return messages
    
    async def save_crdt_operation(self, operation: Dict[str, Any]):
        """Save CRDT operation to database"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO crdt_operations 
                (id, type, data, timestamp, node_id, vector_clock)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                operation['id'],
                operation['type'],
                json.dumps(operation['data']),
                operation['timestamp'],
                operation['node_id'],
                json.dumps(operation['vector_clock'])
            ))
            conn.commit()
    
    async def load_crdt_operations(self) -> List[Dict[str, Any]]:
        """Load CRDT operations from database"""
        operations = []
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("SELECT * FROM crdt_operations ORDER BY timestamp")
            for row in cursor.fetchall():
                operations.append({
                    'id': row[0],
                    'type': row[1],
                    'data': json.loads(row[2]),
                    'timestamp': row[3],
                    'node_id': row[4],
                    'vector_clock': json.loads(row[5])
                })
        return operations
    
    async def add_to_queue(self, recipient_did: str, message_id: str, priority: int = 1):
        """Add message to delivery queue"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO message_queues 
                (recipient_did, message_id, priority, retry_count, created_at, next_retry)
                VALUES (?, ?, ?, 0, ?, ?)
            """, (
                recipient_did,
                message_id,
                priority,
                datetime.now().isoformat(),
                datetime.now().isoformat()
            ))
            conn.commit()
    
    async def get_queue_messages(self, recipient_did: str) -> List[Dict[str, Any]]:
        """Get messages from delivery queue for recipient"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT * FROM message_queues 
                WHERE recipient_did = ? AND next_retry <= ?
                ORDER BY priority DESC, created_at ASC
            """, (recipient_did, datetime.now().isoformat()))
            
            return [dict(zip([col[0] for col in cursor.description], row)) 
                   for row in cursor.fetchall()]
    
    async def update_queue_retry(self, queue_id: int, retry_count: int):
        """Update retry count in queue"""
        next_retry = datetime.now() + timedelta(minutes=min(retry_count * 2, 30))  # Exponential backoff
        
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                UPDATE message_queues 
                SET retry_count = ?, next_retry = ?
                WHERE id = ?
            """, (retry_count, next_retry.isoformat(), queue_id))
            conn.commit()

class MessageEncryption:
    """Message encryption and decryption utilities"""
    
    def __init__(self):
        self.fernet = None
        self._initialize_encryption()
    
    def _initialize_encryption(self):
        """Initialize encryption with a key derived from environment or generate new"""
        password = os.environ.get('CLOUDLESS_ENCRYPTION_KEY', 'default-cloudless-key')
        password_bytes = password.encode()
        salt = b'cloudless-salt'  # In production, use random salt
        
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(password_bytes))
        self.fernet = Fernet(key)
    
    def encrypt_message(self, message: str, method: EncryptionMethod) -> Tuple[str, Optional[str]]:
        """Encrypt message using specified method"""
        if method == EncryptionMethod.NONE:
            return message, None
        elif method == EncryptionMethod.AES256:
            encrypted = self.fernet.encrypt(message.encode())
            return base64.b64encode(encrypted).decode(), 'aes256'
        else:
            # For demo, use AES as fallback
            encrypted = self.fernet.encrypt(message.encode())
            return base64.b64encode(encrypted).decode(), method.value
    
    def decrypt_message(self, encrypted_message: str, method: EncryptionMethod) -> str:
        """Decrypt message"""
        if method == EncryptionMethod.NONE:
            return encrypted_message
        elif method == EncryptionMethod.AES256:
            try:
                encrypted_bytes = base64.b64decode(encrypted_message.encode())
                decrypted = self.fernet.decrypt(encrypted_bytes)
                return decrypted.decode()
            except Exception:
                return encrypted_message  # Return encrypted if decryption fails
        else:
            # For demo, try AES decryption
            try:
                encrypted_bytes = base64.b64decode(encrypted_message.encode())
                decrypted = self.fernet.decrypt(encrypted_bytes)
                return decrypted.decode()
            except Exception:
                return encrypted_message

class P2PService:
    """Main P2P communication service"""
    
    def __init__(self, db_path: str = "p2p.db", node_id: str = None):
        self.db = P2PDatabase(db_path)
        self.node_id = node_id or f"node-{uuid.uuid4().hex[:8]}"
        self.encryption = MessageEncryption()
        self.crdt = CRDTOperation()
        
        # Connected peers and WebSocket connections
        self.connected_peers: Dict[str, websockets.WebSocketServerProtocol] = {}
        self.peer_info: Dict[str, Dict[str, Any]] = {}
        
        # Message processing
        self.message_handlers: Dict[MessageType, Callable] = {}
        self.setup_message_handlers()
        
        # Load existing data
        asyncio.create_task(self.load_p2p_state())
        
        # Start background tasks
        asyncio.create_task(self.periodic_sync())
        asyncio.create_task(self.process_message_queue())
    
    def setup_message_handlers(self):
        """Setup message type handlers"""
        self.message_handlers = {
            MessageType.TEXT: self.handle_text_message,
            MessageType.FILE: self.handle_file_message,
            MessageType.VOICE: self.handle_voice_message,
            MessageType.VIDEO: self.handle_video_message,
            MessageType.BROADCAST: self.handle_broadcast_message,
            MessageType.SYSTEM: self.handle_system_message
        }
    
    async def load_p2p_state(self):
        """Load P2P state from database"""
        try:
            identities = await self.db.load_identities()
            messages = await self.db.load_messages(limit=100)
            crdt_operations = await self.db.load_crdt_operations()
            
            # Restore CRDT operations
            for op in crdt_operations:
                self.crdt.operations.append(op)
            
            # Initialize local identity if none exists
            if not identities:
                await self.create_local_identity()
            
            logger.info(f"Loaded P2P state: {len(identities)} identities, {len(messages)} messages")
            
        except Exception as e:
            logger.error(f"Failed to load P2P state: {e}")
            await self.create_local_identity()
    
    async def create_local_identity(self):
        """Create local identity for this node"""
        # Generate RSA key pair (simplified for demo)
        import secrets
        
        # Generate a simple key pair
        private_key = secrets.token_hex(32)
        public_key = hashlib.sha256(private_key.encode()).hexdigest()
        
        # Encrypt private key
        encrypted_private_key = base64.b64encode(
            self.encryption.fernet.encrypt(private_key.encode())
        ).decode()
        
        identity = Identity(
            did=f"did:cloudless:{self.node_id}",
            public_key=public_key,
            encrypted_private_key=encrypted_private_key,
            profile={
                "name": f"Node {self.node_id}",
                "avatar": "🤖",
                "bio": "Cloudless Internet Node",
                "location": "Unknown"
            },
            connections=[],
            reputation=100.0,
            last_updated=datetime.now()
        )
        
        await self.db.save_identity(identity)
        logger.info(f"Created local identity: {identity.did}")
    
    async def register_peer(self, peer_info: Dict[str, Any]) -> str:
        """Register a new peer"""
        try:
            peer_did = peer_info.get('did')
            if not peer_did:
                peer_did = f"did:cloudless:peer-{uuid.uuid4().hex[:8]}"
            
            # Create identity if not exists
            identity = Identity(
                did=peer_did,
                public_key=peer_info.get('public_key', ''),
                encrypted_private_key=peer_info.get('encrypted_private_key', ''),
                profile=peer_info.get('profile', {}),
                connections=peer_info.get('connections', []),
                reputation=peer_info.get('reputation', 100.0),
                last_updated=datetime.now()
            )
            
            await self.db.save_identity(identity)
            
            logger.info(f"Registered peer: {peer_did}")
            
            # Broadcast peer registration
            await self.broadcast_message({
                'type': 'peer_registered',
                'peer': identity.to_dict()
            })
            
            return peer_did
            
        except Exception as e:
            logger.error(f"Failed to register peer: {e}")
            raise
    
    async def send_message(self, from_did: str, to_did: str, message_type: MessageType, 
                          content: str, encryption_method: EncryptionMethod = EncryptionMethod.AES256,
                          reply_to: str = None, attachments: List[Dict[str, Any]] = None) -> str:
        """Send a message"""
        try:
            message_id = str(uuid.uuid4())
            
            # Encrypt message if required
            encrypted_content, actual_method = content, encryption_method
            if encryption_method != EncryptionMethod.NONE:
                encrypted_content, actual_method = self.encryption.encrypt_message(content, encryption_method)
            
            message = P2PMessage(
                id=message_id,
                from_did=from_did,
                to_did=to_did,
                message_type=message_type,
                content=encrypted_content,
                timestamp=datetime.now(),
                encrypted=encryption_method != EncryptionMethod.NONE,
                encryption_method=EncryptionMethod(actual_method) if actual_method else encryption_method,
                reply_to=reply_to,
                attachments=attachments or []
            )
            
            # Generate CRDT operation
            crdt_op = self.crdt.generate_operation('message_create', message.to_dict(), self.node_id)
            await self.db.save_crdt_operation(crdt_op)
            
            # Save message
            await self.db.save_message(message)
            
            # Add to delivery queue
            await self.db.add_to_queue(to_did, message_id)
            
            # Try immediate delivery to connected peers
            await self.deliver_message(message)
            
            logger.info(f"Message sent: {message_id} from {from_did} to {to_did}")
            
            # Broadcast message to connected clients
            await self.broadcast_message({
                'type': 'message_sent',
                'message': message.to_dict()
            })
            
            return message_id
            
        except Exception as e:
            logger.error(f"Failed to send message: {e}")
            raise
    
    async def deliver_message(self, message: P2PMessage):
        """Deliver message to connected peers"""
        if message.to_did in self.connected_peers:
            try:
                websocket = self.connected_peers[message.to_did]
                
                # Decrypt message for delivery to connected peer
                if message.encrypted:
                    content = self.encryption.decrypt_message(message.content, message.encryption_method)
                else:
                    content = message.content
                
                delivery_message = {
                    'type': 'message_received',
                    'message': {
                        **message.to_dict(),
                        'content': content  # Send decrypted content to peer
                    }
                }
                
                await websocket.send(json.dumps(delivery_message))
                logger.info(f"Message delivered to {message.to_did}: {message.id}")
                
            except Exception as e:
                logger.error(f"Failed to deliver message to {message.to_did}: {e}")
    
    async def handle_text_message(self, message: P2PMessage) -> Dict[str, Any]:
        """Handle text message"""
        # Process text message
        result = {
            'processed': True,
            'message_type': 'text',
            'content_length': len(message.content),
            'encrypted': message.encrypted
        }
        
        # In a real implementation, could process NLP, sentiment analysis, etc.
        return result
    
    async def handle_file_message(self, message: P2PMessage) -> Dict[str, Any]:
        """Handle file message"""
        # Process file message
        result = {
            'processed': True,
            'message_type': 'file',
            'has_attachments': bool(message.attachments),
            'content_length': len(message.content)
        }
        
        # In a real implementation, could handle file transfers
        return result
    
    async def handle_voice_message(self, message: P2PMessage) -> Dict[str, Any]:
        """Handle voice message"""
        # Process voice message
        result = {
            'processed': True,
            'message_type': 'voice',
            'content_type': 'audio'
        }
        
        # In a real implementation, could transcribe or process audio
        return result
    
    async def handle_video_message(self, message: P2PMessage) -> Dict[str, Any]:
        """Handle video message"""
        # Process video message
        result = {
            'processed': True,
            'message_type': 'video',
            'content_type': 'video'
        }
        
        # In a real implementation, could process video
        return result
    
    async def handle_broadcast_message(self, message: P2PMessage) -> Dict[str, Any]:
        """Handle broadcast message"""
        # Broadcast to all connected peers
        await self.broadcast_to_all(message)
        
        result = {
            'processed': True,
            'message_type': 'broadcast',
            'delivered_to': len(self.connected_peers)
        }
        
        return result
    
    async def handle_system_message(self, message: P2PMessage) -> Dict[str, Any]:
        """Handle system message"""
        # Process system message
        result = {
            'processed': True,
            'message_type': 'system',
            'action': 'system_processed'
        }
        
        return result
    
    async def broadcast_message(self, message: Dict[str, Any]):
        """Broadcast message to all connected peers"""
        if not self.connected_peers:
            return
        
        message_json = json.dumps(message)
        disconnected_peers = set()
        
        for peer_did, websocket in self.connected_peers.items():
            try:
                await websocket.send(message_json)
            except websockets.exceptions.ConnectionClosed:
                disconnected_peers.add(peer_did)
        
        # Remove disconnected peers
        for peer_did in disconnected_peers:
            del self.connected_peers[peer_did]
    
    async def broadcast_to_all(self, message: P2PMessage):
        """Broadcast message to all connected peers"""
        broadcast_msg = {
            'type': 'broadcast_message',
            'message': message.to_dict()
        }
        
        await self.broadcast_message(broadcast_msg)
    
    async def periodic_sync(self):
        """Periodic synchronization with peer nodes"""
        while True:
            try:
                await asyncio.sleep(30)  # Sync every 30 seconds
                
                # Sync CRDT operations with peers
                if self.crdt.operations:
                    sync_message = {
                        'type': 'crdt_sync',
                        'operations': self.crdt.operations[-10:],  # Send last 10 operations
                        'vector_clock': self.crdt.vector_clock
                    }
                    await self.broadcast_message(sync_message)
                
                # Update peer health
                for peer_did in list(self.connected_peers.keys()):
                    if peer_did not in self.peer_info:
                        continue
                    
                    last_seen = self.peer_info[peer_did].get('last_seen')
                    if last_seen:
                        time_diff = (datetime.now() - datetime.fromisoformat(last_seen)).total_seconds()
                        if time_diff > 300:  # 5 minutes
                            logger.info(f"Peer {peer_did} appears offline")
                            
            except Exception as e:
                logger.error(f"Periodic sync failed: {e}")
    
    async def process_message_queue(self):
        """Process pending messages in delivery queue"""
        while True:
            try:
                await asyncio.sleep(5)  # Check every 5 seconds
                
                # Process queue for each connected peer
                for peer_did in self.connected_peers.keys():
                    queue_messages = await self.db.get_queue_messages(peer_did)
                    
                    for queue_msg in queue_messages:
                        try:
                            message_id = queue_msg['message_id']
                            # Load and deliver message
                            # In real implementation, would query for specific message
                            
                            await self.db.update_queue_retry(queue_msg['id'], queue_msg['retry_count'] + 1)
                            
                        except Exception as e:
                            logger.error(f"Failed to process queue message: {e}")
                
            except Exception as e:
                logger.error(f"Message queue processing failed: {e}")
    
    async def handle_websocket_client(self, websocket, path):
        """Handle new WebSocket client connection"""
        try:
            peer_did = None
            logger.info(f"Client connected: {websocket.remote_address}")
            
            async for message in websocket:
                try:
                    data = json.loads(message)
                    message_type = data.get('type')
                    
                    if message_type == 'register_peer':
                        peer_did = await self.register_peer(data.get('peer_info', {}))
                        self.connected_peers[peer_did] = websocket
                        self.peer_info[peer_did] = {
                            'connected_at': datetime.now().isoformat(),
                            'last_seen': datetime.now().isoformat(),
                            'address': str(websocket.remote_address)
                        }
                        
                        await websocket.send(json.dumps({
                            'type': 'peer_registered',
                            'peer_did': peer_did,
                            'node_did': f"did:cloudless:{self.node_id}"
                        }))
                    
                    elif message_type == 'send_message':
                        peer_did = data.get('peer_did')
                        if peer_did:
                            await self.send_message(
                                f"did:cloudless:{self.node_id}",
                                peer_did,
                                MessageType(data.get('message_type', 'text')),
                                data.get('content', ''),
                                EncryptionMethod(data.get('encryption_method', 'aes256'))
                            )
                    
                    elif message_type == 'get_messages':
                        # Return recent messages
                        messages = await self.db.load_messages(limit=50)
                        await websocket.send(json.dumps({
                            'type': 'messages',
                            'messages': [msg.to_dict() for msg in messages]
                        }))
                    
                    elif message_type == 'crdt_sync':
                        # Handle CRDT synchronization
                        received_ops = data.get('operations', [])
                        if received_ops:
                            self.crdt.merge_operations(received_ops)
                            # Save merged operations
                            for op in received_ops:
                                await self.db.save_crdt_operation(op)
                    
                    # Update last seen
                    if peer_did and peer_did in self.peer_info:
                        self.peer_info[peer_did]['last_seen'] = datetime.now().isoformat()
                
                except json.JSONDecodeError:
                    logger.warning(f"Invalid JSON from client: {message}")
                except Exception as e:
                    logger.error(f"Error handling client message: {e}")
                    
        except Exception as e:
            logger.error(f"WebSocket error: {e}")
        finally:
            if peer_did:
                self.connected_peers.pop(peer_did, None)
                self.peer_info.pop(peer_did, None)
                logger.info(f"Peer disconnected: {peer_did}")
    
    async def start_server(self, host: str = "localhost", port: int = 8081):
        """Start the P2P service WebSocket server"""
        try:
            logger.info(f"Starting P2P Service on {host}:{port}")
            async with websockets.serve(self.handle_websocket_client, host, port):
                logger.info("P2P Service started successfully")
                await asyncio.Future()  # Run forever
        except Exception as e:
            logger.error(f"Failed to start P2P server: {e}")
            raise
    
    def get_service_stats(self) -> Dict[str, Any]:
        """Get service statistics"""
        return {
            'node_id': self.node_id,
            'connected_peers': len(self.connected_peers),
            'total_operations': len(self.crdt.operations),
            'peer_count': len(self.peer_info),
            'encryption_enabled': True
        }

# Main entry point
async def main():
    """Main function to run the P2P service"""
    try:
        p2p_service = P2PService()
        await p2p_service.start_server()
    except KeyboardInterrupt:
        logger.info("Shutting down P2P Service...")
    except Exception as e:
        logger.error(f"P2P Service failed: {e}")
        raise

if __name__ == "__main__":
    asyncio.run(main())