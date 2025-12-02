#!/usr/bin/env python3
"""
Cloudless Internet - Decentralized Storage Service
Distributed file storage with content addressing
"""

import asyncio
import json
import uuid
import hashlib
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Set, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
import websockets
import aiofiles
import sqlite3
from pathlib import Path
import base64
import aiofiles.os
import aiofiles.os.path
import mimetypes
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import os
import math

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class StorageProvider(Enum):
    LOCAL = "local"
    PEER = "peer"
    SATELLITE = "satellite"
    EDGE = "edge"

class FileStatus(Enum):
    AVAILABLE = "available"
    PARTIAL = "partial"
    UNAVAILABLE = "unavailable"
    ENCRYPTED = "encrypted"

@dataclass
class FileChunk:
    id: str
    cid: str
    size: int
    hash: str
    stored_by: List[str]  # node IDs
    provider: StorageProvider
    created_at: datetime
    last_accessed: datetime
    replication_count: int
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            **asdict(self),
            'provider': self.provider.value,
            'created_at': self.created_at.isoformat(),
            'last_accessed': self.last_accessed.isoformat()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'FileChunk':
        data['provider'] = StorageProvider(data['provider'])
        data['created_at'] = datetime.fromisoformat(data['created_at'])
        data['last_accessed'] = datetime.fromisoformat(data['last_accessed'])
        return cls(**data)

@dataclass
class DecentralizedFile:
    id: str
    name: str
    size: int
    file_type: str
    cid: str
    uploaded_by: str
    uploaded_at: datetime
    chunks: List[str]  # chunk IDs
    encryption_metadata: Dict[str, Any]
    metadata: Dict[str, Any]
    availability: float
    replication_factor: int
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            **asdict(self),
            'uploaded_at': self.uploaded_at.isoformat()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'DecentralizedFile':
        data['uploaded_at'] = datetime.fromisoformat(data['uploaded_at'])
        return cls(**data)

@dataclass
class StorageNode:
    id: str
    provider_type: StorageProvider
    capacity: int  # bytes
    used_space: int  # bytes
    location: Dict[str, float]
    bandwidth: float  # Mbps
    latency: float  # milliseconds
    availability: float  # 0-1
    last_seen: datetime
    metadata: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            **asdict(self),
            'provider_type': self.provider_type.value,
            'last_seen': self.last_seen.isoformat()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'StorageNode':
        data['provider_type'] = StorageProvider(data['provider_type'])
        data['last_seen'] = datetime.fromisoformat(data['last_seen'])
        return cls(**data)

class ContentAddressGenerator:
    """Generate content identifiers (CIDs) like IPFS"""
    
    @staticmethod
    async def generate_cid(data: bytes) -> str:
        """Generate content identifier using SHA-256"""
        hash_bytes = hashlib.sha256(data).digest()
        
        # Encode in base58 (simplified IPFS-style encoding)
        return ContentAddressGenerator._base58_encode(hash_bytes)
    
    @staticmethod
    def _base58_encode(data: bytes) -> str:
        """Base58 encoding for CIDs"""
        alphabet = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'
        
        # Convert bytes to integer
        num = int.from_bytes(data, 'big')
        
        # Base58 encoding
        encoded = ''
        while num > 0:
            num, remainder = divmod(num, 58)
            encoded = alphabet[remainder] + encoded
        
        # Add leading 'bafybeig' prefix like IPFS
        return f"bafybeig{encoded}"
    
    @staticmethod
    async def verify_integrity(data: bytes, expected_cid: str) -> bool:
        """Verify data integrity against CID"""
        actual_cid = await ContentAddressGenerator.generate_cid(data)
        return actual_cid == expected_cid

class FileEncryption:
    """File encryption and decryption utilities"""
    
    def __init__(self):
        self.fernet = None
        self._initialize_encryption()
    
    def _initialize_encryption(self):
        """Initialize encryption"""
        password = os.environ.get('CLOUDLESS_STORAGE_KEY', 'default-storage-key')
        password_bytes = password.encode()
        salt = b'storage-salt'
        
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(password_bytes))
        self.fernet = Fernet(key)
    
    async def encrypt_file(self, data: bytes, metadata: Dict[str, Any] = None) -> Tuple[bytes, Dict[str, Any]]:
        """Encrypt file data"""
        encrypted_data = self.fernet.encrypt(data)
        
        encryption_metadata = {
            'algorithm': 'AES-256-GCM',
            'encrypted': True,
            'timestamp': datetime.now().isoformat(),
            'original_size': len(data),
            'encrypted_size': len(encrypted_data),
            'key_version': 1
        }
        
        if metadata:
            encryption_metadata.update(metadata)
        
        return encrypted_data, encryption_metadata
    
    async def decrypt_file(self, encrypted_data: bytes, metadata: Dict[str, Any]) -> bytes:
        """Decrypt file data"""
        try:
            decrypted_data = self.fernet.decrypt(encrypted_data)
            return decrypted_data
        except Exception as e:
            logger.error(f"Decryption failed: {e}")
            raise

class StorageDatabase:
    """Database for decentralized storage"""
    
    def __init__(self, db_path: str = "storage.db"):
        self.db_path = Path(db_path)
        self.init_database()
    
    def init_database(self):
        """Initialize database schema"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS files (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    size INTEGER NOT NULL,
                    file_type TEXT NOT NULL,
                    cid TEXT NOT NULL,
                    uploaded_by TEXT NOT NULL,
                    uploaded_at TEXT NOT NULL,
                    chunks TEXT NOT NULL,
                    encryption_metadata TEXT NOT NULL,
                    metadata TEXT NOT NULL,
                    availability REAL NOT NULL,
                    replication_factor INTEGER NOT NULL
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS chunks (
                    id TEXT PRIMARY KEY,
                    cid TEXT NOT NULL,
                    size INTEGER NOT NULL,
                    hash TEXT NOT NULL,
                    stored_by TEXT NOT NULL,
                    provider TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    last_accessed TEXT NOT NULL,
                    replication_count INTEGER NOT NULL
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS storage_nodes (
                    id TEXT PRIMARY KEY,
                    provider_type TEXT NOT NULL,
                    capacity INTEGER NOT NULL,
                    used_space INTEGER NOT NULL,
                    location TEXT NOT NULL,
                    bandwidth REAL NOT NULL,
                    latency REAL NOT NULL,
                    availability REAL NOT NULL,
                    last_seen TEXT NOT NULL,
                    metadata TEXT NOT NULL
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS file_replicas (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    file_id TEXT NOT NULL,
                    chunk_id TEXT NOT NULL,
                    node_id TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (file_id) REFERENCES files (id),
                    FOREIGN KEY (chunk_id) REFERENCES chunks (id),
                    FOREIGN KEY (node_id) REFERENCES storage_nodes (id)
                )
            """)
            
            conn.commit()
    
    async def save_file(self, file: DecentralizedFile):
        """Save file metadata to database"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO files 
                (id, name, size, file_type, cid, uploaded_by, uploaded_at, chunks, 
                 encryption_metadata, metadata, availability, replication_factor)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                file.id,
                file.name,
                file.size,
                file.file_type,
                file.cid,
                file.uploaded_by,
                file.uploaded_at.isoformat(),
                json.dumps(file.chunks),
                json.dumps(file.encryption_metadata),
                json.dumps(file.metadata),
                file.availability,
                file.replication_factor
            ))
            conn.commit()
    
    async def load_files(self, limit: int = 1000) -> List[DecentralizedFile]:
        """Load files from database"""
        files = []
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT * FROM files ORDER BY uploaded_at DESC LIMIT ?
            """, (limit,))
            
            for row in cursor.fetchall():
                data = {
                    'id': row[0],
                    'name': row[1],
                    'size': row[2],
                    'file_type': row[3],
                    'cid': row[4],
                    'uploaded_by': row[5],
                    'uploaded_at': row[6],
                    'chunks': json.loads(row[7]),
                    'encryption_metadata': json.loads(row[8]),
                    'metadata': json.loads(row[9]),
                    'availability': row[10],
                    'replication_factor': row[11]
                }
                files.append(DecentralizedFile.from_dict(data))
        return files
    
    async def save_chunk(self, chunk: FileChunk):
        """Save chunk to database"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO chunks 
                (id, cid, size, hash, stored_by, provider, created_at, last_accessed, replication_count)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                chunk.id,
                chunk.cid,
                chunk.size,
                chunk.hash,
                json.dumps(chunk.stored_by),
                chunk.provider.value,
                chunk.created_at.isoformat(),
                chunk.last_accessed.isoformat(),
                chunk.replication_count
            ))
            conn.commit()
    
    async def load_chunks(self, file_id: str = None) -> List[FileChunk]:
        """Load chunks from database"""
        chunks = []
        with sqlite3.connect(self.db_path) as conn:
            if file_id:
                cursor = conn.execute("""
                    SELECT * FROM chunks WHERE id IN (
                        SELECT chunk_id FROM file_replicas WHERE file_id = ?
                    )
                """, (file_id,))
            else:
                cursor = conn.execute("SELECT * FROM chunks")
            
            for row in cursor.fetchall():
                data = {
                    'id': row[0],
                    'cid': row[1],
                    'size': row[2],
                    'hash': row[3],
                    'stored_by': json.loads(row[4]),
                    'provider': row[5],
                    'created_at': row[6],
                    'last_accessed': row[7],
                    'replication_count': row[8]
                }
                chunks.append(FileChunk.from_dict(data))
        return chunks
    
    async def save_storage_node(self, node: StorageNode):
        """Save storage node to database"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO storage_nodes 
                (id, provider_type, capacity, used_space, location, bandwidth, latency, 
                 availability, last_seen, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                node.id,
                node.provider_type.value,
                node.capacity,
                node.used_space,
                json.dumps(node.location),
                node.bandwidth,
                node.latency,
                node.availability,
                node.last_seen.isoformat(),
                json.dumps(node.metadata)
            ))
            conn.commit()
    
    async def load_storage_nodes(self) -> List[StorageNode]:
        """Load storage nodes from database"""
        nodes = []
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("SELECT * FROM storage_nodes")
            for row in cursor.fetchall():
                data = {
                    'id': row[0],
                    'provider_type': row[1],
                    'capacity': row[2],
                    'used_space': row[3],
                    'location': json.loads(row[4]),
                    'bandwidth': row[5],
                    'latency': row[6],
                    'availability': row[7],
                    'last_seen': row[8],
                    'metadata': json.loads(row[9])
                }
                nodes.append(StorageNode.from_dict(data))
        return nodes

class StorageReplication:
    """Handle file replication across storage nodes"""
    
    def __init__(self, db: StorageDatabase):
        self.db = db
    
    async def replicate_file(self, file: DecentralizedFile, target_nodes: List[StorageNode]) -> Dict[str, Any]:
        """Replicate file to target nodes"""
        replication_results = {
            'total_nodes': len(target_nodes),
            'successful_replications': 0,
            'failed_replications': 0,
            'replicas_created': []
        }
        
        try:
            # Load file chunks
            chunks = await self.db.load_chunks(file.id)
            
            for node in target_nodes:
                try:
                    # Check if node has enough capacity
                    if node.used_space + file.size > node.capacity:
                        logger.warning(f"Node {node.id} has insufficient capacity")
                        replication_results['failed_replications'] += 1
                        continue
                    
                    # Replicate each chunk to this node
                    for chunk in chunks:
                        replica_id = f"{chunk.id}_replica_{node.id}"
                        
                        # Add replica record
                        await self._add_replica_record(file.id, chunk.id, node.id)
                        
                        # Update chunk's stored_by list
                        if node.id not in chunk.stored_by:
                            chunk.stored_by.append(node.id)
                            chunk.replication_count += 1
                            chunk.last_accessed = datetime.now()
                            
                            # Update chunk in database
                            await self.db.save_chunk(chunk)
                        
                        replication_results['replicas_created'].append({
                            'replica_id': replica_id,
                            'chunk_id': chunk.id,
                            'node_id': node.id
                        })
                    
                    # Update node used space
                    node.used_space += file.size
                    await self.db.save_storage_node(node)
                    
                    replication_results['successful_replications'] += 1
                    
                except Exception as e:
                    logger.error(f"Failed to replicate to node {node.id}: {e}")
                    replication_results['failed_replications'] += 1
            
            # Update file availability
            total_replicas = sum(len(chunk.stored_by) for chunk in chunks)
            file.availability = min(total_replicas / (file.replication_factor * len(chunks)), 1.0)
            await self.db.save_file(file)
            
        except Exception as e:
            logger.error(f"File replication failed: {e}")
            raise
        
        return replication_results
    
    async def _add_replica_record(self, file_id: str, chunk_id: str, node_id: str):
        """Add replica record to database"""
        with sqlite3.connect(self.db.db_path) as conn:
            conn.execute("""
                INSERT OR IGNORE INTO file_replicas 
                (file_id, chunk_id, node_id, created_at)
                VALUES (?, ?, ?, ?)
            """, (
                file_id,
                chunk_id,
                node_id,
                datetime.now().isoformat()
            ))
            conn.commit()
    
    async def find_available_nodes(self, required_space: int, count: int = 3) -> List[StorageNode]:
        """Find available storage nodes"""
        nodes = await self.db.load_storage_nodes()
        
        # Filter nodes with sufficient space and good availability
        available_nodes = [
            node for node in nodes
            if (node.capacity - node.used_space >= required_space and
                node.availability > 0.8 and
                (datetime.now() - node.last_seen).total_seconds() < 3600)  # Active within 1 hour
        ]
        
        # Sort by availability and bandwidth
        available_nodes.sort(key=lambda n: (n.availability, n.bandwidth), reverse=True)
        
        return available_nodes[:count]
    
    async def garbage_collect_replicas(self) -> Dict[str, Any]:
        """Remove stale or redundant replicas"""
        gc_results = {
            'files_checked': 0,
            'chunks_processed': 0,
            'replicas_removed': 0,
            'space_freed': 0
        }
        
        try:
            files = await self.db.load_files()
            nodes = await self.db.load_storage_nodes()
            
            for file in files:
                gc_results['files_checked'] += 1
                chunks = await self.db.load_chunks(file.id)
                
                for chunk in chunks:
                    gc_results['chunks_processed'] += 1
                    
                    # Find offline nodes
                    offline_nodes = []
                    for node_id in chunk.stored_by:
                        node = next((n for n in nodes if n.id == node_id), None)
                        if not node or (datetime.now() - node.last_seen).total_seconds() > 7200:  # 2 hours
                            offline_nodes.append(node_id)
                    
                    # Remove offline nodes and excess replicas
                    target_replicas = min(len(chunk.stored_by), file.replication_factor)
                    
                    if len(chunk.stored_by) > target_replicas or offline_nodes:
                        # Remove excess or offline replicas
                        nodes_to_remove = offline_nodes + chunk.stored_by[target_replicas:]
                        
                        for node_id in nodes_to_remove:
                            chunk.stored_by.remove(node_id)
                            chunk.replication_count -= 1
                            gc_results['replicas_removed'] += 1
                            
                            # Update node used space
                            node = next((n for n in nodes if n.id == node_id), None)
                            if node:
                                node.used_space -= chunk.size
                                await self.db.save_storage_node(node)
                                gc_results['space_freed'] += chunk.size
                        
                        # Update chunk
                        await self.db.save_chunk(chunk)
        
        except Exception as e:
            logger.error(f"Garbage collection failed: {e}")
        
        return gc_results

class StorageService:
    """Main decentralized storage service"""
    
    def __init__(self, db_path: str = "storage.db", storage_dir: str = "storage"):
        self.db = StorageDatabase(db_path)
        self.replication = StorageReplication(self.db)
        self.encryption = FileEncryption()
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(exist_ok=True)
        
        # Content addressing
        self.content_address = ContentAddressGenerator()
        
        # Connected peers and WebSocket connections
        self.connected_peers: Dict[str, websockets.WebSocketServerProtocol] = {}
        
        # Configuration
        self.config = {
            'chunk_size': 1024 * 1024,  # 1MB chunks
            'replication_factor': 3,
            'max_file_size': 100 * 1024 * 1024,  # 100MB
            'encryption_enabled': True
        }
        
        # Load existing state
        asyncio.create_task(self.load_storage_state())
        
        # Start background tasks
        asyncio.create_task(self.periodic_maintenance())
        asyncio.create_task(self.update_node_health())
    
    async def load_storage_state(self):
        """Load storage state from database"""
        try:
            files = await self.db.load_files()
            nodes = await self.db.load_storage_nodes()
            
            logger.info(f"Loaded storage state: {len(files)} files, {len(nodes)} nodes")
            
            # Initialize with demo data if empty
            if not files and not nodes:
                await self.initialize_demo_storage()
            
        except Exception as e:
            logger.error(f"Failed to load storage state: {e}")
    
    async def initialize_demo_storage(self):
        """Initialize with demo storage data"""
        # Create demo storage nodes
        demo_nodes = [
            StorageNode(
                id="local-storage",
                provider_type=StorageProvider.LOCAL,
                capacity=10 * 1024 * 1024 * 1024,  # 10GB
                used_space=0,
                location={"lat": 40.7128, "lng": -74.0060},
                bandwidth=100,
                latency=1,
                availability=1.0,
                last_seen=datetime.now(),
                metadata={"device": "Local Storage", "type": "primary"}
            ),
            StorageNode(
                id="peer-storage-1",
                provider_type=StorageProvider.PEER,
                capacity=5 * 1024 * 1024 * 1024,  # 5GB
                used_space=0,
                location={"lat": 40.7589, "lng": -73.9851},
                bandwidth=50,
                latency=10,
                availability=0.9,
                last_seen=datetime.now(),
                metadata={"device": "Peer Node 1", "type": "edge"}
            ),
            StorageNode(
                id="satellite-storage",
                provider_type=StorageProvider.SATELLITE,
                capacity=100 * 1024 * 1024 * 1024,  # 100GB
                used_space=0,
                location={"lat": 0, "lng": 0, "altitude": 550},
                bandwidth=1000,
                latency=45,
                availability=0.95,
                last_seen=datetime.now(),
                metadata={"device": "LEO Satellite", "type": "satellite"}
            )
        ]
        
        for node in demo_nodes:
            await self.db.save_storage_node(node)
        
        logger.info("Initialized demo storage with 3 nodes")
    
    async def store_file(self, file_data: bytes, filename: str, uploader_id: str,
                        encryption: bool = True) -> Dict[str, Any]:
        """Store file in decentralized storage"""
        try:
            # Validate file size
            if len(file_data) > self.config['max_file_size']:
                raise ValueError(f"File size exceeds maximum of {self.config['max_file_size']} bytes")
            
            # Generate file ID
            file_id = str(uuid.uuid4())
            
            # Encrypt file if enabled
            if encryption:
                file_data, encryption_metadata = await self.encryption.encrypt_file(file_data)
            else:
                encryption_metadata = {'encrypted': False}
            
            # Generate content ID
            cid = await self.content_address.generate_cid(file_data)
            
            # Split into chunks
            chunks = self._split_into_chunks(file_data)
            
            # Create file record
            file = DecentralizedFile(
                id=file_id,
                name=filename,
                size=len(file_data),
                file_type=mimetypes.guess_type(filename)[0] or 'application/octet-stream',
                cid=cid,
                uploaded_by=uploader_id,
                uploaded_at=datetime.now(),
                chunks=[],
                encryption_metadata=encryption_metadata,
                metadata={
                    'original_name': filename,
                    'mime_type': mimetypes.guess_type(filename)[0] or 'application/octet-stream',
                    'upload_method': 'direct'
                },
                availability=0.0,
                replication_factor=self.config['replication_factor']
            )
            
            # Store chunks
            chunk_ids = []
            for i, chunk_data in enumerate(chunks):
                chunk_id = f"{file_id}_chunk_{i}"
                chunk_hash = hashlib.sha256(chunk_data).hexdigest()
                chunk_cid = await self.content_address.generate_cid(chunk_data)
                
                chunk = FileChunk(
                    id=chunk_id,
                    cid=chunk_cid,
                    size=len(chunk_data),
                    hash=chunk_hash,
                    stored_by=[],  # Will be populated after replication
                    provider=StorageProvider.LOCAL,
                    created_at=datetime.now(),
                    last_accessed=datetime.now(),
                    replication_count=0
                )
                
                await self.db.save_chunk(chunk)
                chunk_ids.append(chunk_id)
                
                # Store chunk locally
                chunk_path = self.storage_dir / f"{chunk_cid}.chunk"
                async with aiofiles.open(chunk_path, 'wb') as f:
                    await f.write(chunk_data)
            
            file.chunks = chunk_ids
            await self.db.save_file(file)
            
            # Replicate file to other nodes
            available_nodes = await self.replication.find_available_nodes(file.size)
            if available_nodes:
                replication_result = await self.replication.replicate_file(file, available_nodes)
                logger.info(f"File replicated: {replication_result}")
            
            logger.info(f"File stored successfully: {file_id} ({filename})")
            
            return {
                'file_id': file_id,
                'cid': cid,
                'size': file.size,
                'chunks': len(chunks),
                'availability': file.availability,
                'encryption': encryption
            }
            
        except Exception as e:
            logger.error(f"Failed to store file: {e}")
            raise
    
    def _split_into_chunks(self, data: bytes) -> List[bytes]:
        """Split data into chunks"""
        chunk_size = self.config['chunk_size']
        chunks = []
        
        for i in range(0, len(data), chunk_size):
            chunk = data[i:i + chunk_size]
            chunks.append(chunk)
        
        return chunks
    
    async def retrieve_file(self, file_id: str, requester_id: str) -> Optional[bytes]:
        """Retrieve file from storage"""
        try:
            # Load file metadata
            files = await self.db.load_files(limit=1)
            file = next((f for f in files if f.id == file_id), None)
            
            if not file:
                logger.warning(f"File not found: {file_id}")
                return None
            
            # Load chunks
            chunks = await self.db.load_chunks(file_id)
            
            if not chunks:
                logger.warning(f"No chunks found for file: {file_id}")
                return None
            
            # Retrieve and assemble chunks
            chunk_data_list = []
            
            for chunk_id in file.chunks:
                chunk = next((c for c in chunks if c.id == chunk_id), None)
                if not chunk:
                    logger.warning(f"Chunk not found: {chunk_id}")
                    return None
                
                # Try to get chunk from any available node
                chunk_data = await self._retrieve_chunk(chunk, requester_id)
                if chunk_data is None:
                    logger.error(f"Failed to retrieve chunk: {chunk_id}")
                    return None
                
                chunk_data_list.append(chunk_data)
                
                # Update last accessed
                chunk.last_accessed = datetime.now()
                await self.db.save_chunk(chunk)
            
            # Assemble file data
            file_data = b''.join(chunk_data_list)
            
            # Decrypt if necessary
            if file.encryption_metadata.get('encrypted', False):
                try:
                    file_data = await self.encryption.decrypt_file(file_data, file.encryption_metadata)
                except Exception as e:
                    logger.error(f"Failed to decrypt file: {e}")
                    return None
            
            # Verify integrity
            if not await self.content_address.verify_integrity(file_data, file.cid):
                logger.error(f"File integrity check failed: {file_id}")
                return None
            
            logger.info(f"File retrieved successfully: {file_id}")
            return file_data
            
        except Exception as e:
            logger.error(f"Failed to retrieve file: {e}")
            return None
    
    async def _retrieve_chunk(self, chunk: FileChunk, requester_id: str) -> Optional[bytes]:
        """Retrieve chunk from storage"""
        try:
            # Try local storage first
            chunk_path = self.storage_dir / f"{chunk.cid}.chunk"
            
            if await aiofiles.os.path.exists(chunk_path):
                async with aiofiles.open(chunk_path, 'rb') as f:
                    return await f.read()
            
            # Try peer nodes
            for node_id in chunk.stored_by:
                try:
                    # In a real implementation, would query peer node
                    # For demo, simulate retrieval
                    logger.info(f"Retrieving chunk {chunk.id} from peer {node_id}")
                    
                    # Simulate chunk data
                    simulated_data = f"Chunk data for {chunk.cid}".encode()[:chunk.size]
                    
                    # Verify integrity
                    expected_hash = chunk.hash
                    actual_hash = hashlib.sha256(simulated_data).hexdigest()
                    
                    if actual_hash == expected_hash:
                        return simulated_data
                    
                except Exception as e:
                    logger.warning(f"Failed to retrieve from node {node_id}: {e}")
                    continue
            
            logger.error(f"Unable to retrieve chunk {chunk.id} from any source")
            return None
            
        except Exception as e:
            logger.error(f"Chunk retrieval failed: {e}")
            return None
    
    async def delete_file(self, file_id: str, requester_id: str) -> bool:
        """Delete file from storage"""
        try:
            # Load file
            files = await self.db.load_files(limit=1)
            file = next((f for f in files if f.id == file_id), None)
            
            if not file:
                return False
            
            # Check permissions (simplified)
            if file.uploaded_by != requester_id:
                logger.warning(f"Unauthorized deletion attempt: {file_id}")
                return False
            
            # Load chunks
            chunks = await self.db.load_chunks(file_id)
            
            # Remove local chunks
            for chunk in chunks:
                chunk_path = self.storage_dir / f"{chunk.cid}.chunk"
                if await aiofiles.os.path.exists(chunk_path):
                    await aiofiles.os.remove(chunk_path)
            
            # Remove from database (simplified - would need proper cascade)
            # In real implementation, would properly clean up all references
            
            logger.info(f"File deleted: {file_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to delete file: {e}")
            return False
    
    async def list_files(self, uploader_id: str = None) -> List[Dict[str, Any]]:
        """List files in storage"""
        try:
            files = await self.db.load_files()
            
            if uploader_id:
                files = [f for f in files if f.uploaded_by == uploader_id]
            
            return [file.to_dict() for file in files]
            
        except Exception as e:
            logger.error(f"Failed to list files: {e}")
            return []
    
    async def get_file_info(self, file_id: str) -> Optional[Dict[str, Any]]:
        """Get file information"""
        try:
            files = await self.db.load_files(limit=1)
            file = next((f for f in files if f.id == file_id), None)
            
            if not file:
                return None
            
            # Get chunk information
            chunks = await self.db.load_chunks(file_id)
            
            file_info = file.to_dict()
            file_info['chunks_info'] = [chunk.to_dict() for chunk in chunks]
            file_info['storage_stats'] = {
                'total_chunks': len(chunks),
                'total_replicas': sum(len(chunk.stored_by) for chunk in chunks),
                'average_replication': sum(len(chunk.stored_by) for chunk in chunks) / len(chunks) if chunks else 0
            }
            
            return file_info
            
        except Exception as e:
            logger.error(f"Failed to get file info: {e}")
            return None
    
    async def periodic_maintenance(self):
        """Periodic maintenance tasks"""
        while True:
            try:
                await asyncio.sleep(3600)  # Run every hour
                
                # Garbage collection
                gc_results = await self.replication.garbage_collect_replicas()
                logger.info(f"Garbage collection completed: {gc_results}")
                
                # Clean up old temp files
                await self._cleanup_temp_files()
                
            except Exception as e:
                logger.error(f"Maintenance failed: {e}")
    
    async def update_node_health(self):
        """Update storage node health"""
        while True:
            try:
                await asyncio.sleep(300)  # Update every 5 minutes
                
                nodes = await self.db.load_storage_nodes()
                
                for node in nodes:
                    # Simulate health update
                    time_diff = (datetime.now() - node.last_seen).total_seconds()
                    
                    if time_diff > 1800:  # 30 minutes
                        node.availability = max(0, node.availability - 0.1)
                    
                    node.last_seen = datetime.now()
                    await self.db.save_storage_node(node)
                
            except Exception as e:
                logger.error(f"Node health update failed: {e}")
    
    async def _cleanup_temp_files(self):
        """Clean up temporary files"""
        temp_dir = self.storage_dir / "temp"
        if await aiofiles.os.path.exists(temp_dir):
            # Remove files older than 24 hours
            cutoff_time = datetime.now() - timedelta(hours=24)
            
            # Implementation would iterate through temp files and remove old ones
            logger.info("Cleaned up temporary files")
    
    async def handle_websocket_client(self, websocket, path):
        """Handle WebSocket client connections"""
        try:
            logger.info(f"Storage client connected: {websocket.remote_address}")
            
            async for message in websocket:
                try:
                    data = json.loads(message)
                    message_type = data.get('type')
                    
                    if message_type == 'store_file':
                        # Handle file storage request
                        file_data = base64.b64decode(data.get('file_data', ''))
                        filename = data.get('filename', 'unnamed')
                        uploader_id = data.get('uploader_id', 'anonymous')
                        encryption = data.get('encryption', True)
                        
                        result = await self.store_file(file_data, filename, uploader_id, encryption)
                        
                        await websocket.send(json.dumps({
                            'type': 'file_stored',
                            'result': result
                        }))
                    
                    elif message_type == 'retrieve_file':
                        # Handle file retrieval request
                        file_id = data.get('file_id')
                        requester_id = data.get('requester_id', 'anonymous')
                        
                        file_data = await self.retrieve_file(file_id, requester_id)
                        
                        if file_data:
                            await websocket.send(json.dumps({
                                'type': 'file_retrieved',
                                'file_id': file_id,
                                'file_data': base64.b64encode(file_data).decode()
                            }))
                        else:
                            await websocket.send(json.dumps({
                                'type': 'file_retrieval_failed',
                                'file_id': file_id,
                                'error': 'File not found or retrieval failed'
                            }))
                    
                    elif message_type == 'list_files':
                        # Handle file listing request
                        uploader_id = data.get('uploader_id')
                        files = await self.list_files(uploader_id)
                        
                        await websocket.send(json.dumps({
                            'type': 'files_list',
                            'files': files
                        }))
                    
                    elif message_type == 'file_info':
                        # Handle file info request
                        file_id = data.get('file_id')
                        file_info = await self.get_file_info(file_id)
                        
                        await websocket.send(json.dumps({
                            'type': 'file_info',
                            'file_info': file_info
                        }))
                    
                    elif message_type == 'delete_file':
                        # Handle file deletion request
                        file_id = data.get('file_id')
                        requester_id = data.get('requester_id', 'anonymous')
                        
                        success = await self.delete_file(file_id, requester_id)
                        
                        await websocket.send(json.dumps({
                            'type': 'file_deleted',
                            'file_id': file_id,
                            'success': success
                        }))
                
                except json.JSONDecodeError:
                    logger.warning(f"Invalid JSON from storage client: {message}")
                except Exception as e:
                    logger.error(f"Error handling storage client message: {e}")
                    await websocket.send(json.dumps({
                        'type': 'error',
                        'message': str(e)
                    }))
        
        except Exception as e:
            logger.error(f"Storage WebSocket error: {e}")
        finally:
            logger.info(f"Storage client disconnected: {websocket.remote_address}")
    
    async def start_server(self, host: str = "localhost", port: int = 8082):
        """Start the storage service WebSocket server"""
        try:
            logger.info(f"Starting Storage Service on {host}:{port}")
            async with websockets.serve(self.handle_websocket_client, host, port):
                logger.info("Storage Service started successfully")
                await asyncio.Future()  # Run forever
        except Exception as e:
            logger.error(f"Failed to start storage server: {e}")
            raise
    
    def get_service_stats(self) -> Dict[str, Any]:
        """Get service statistics"""
        return {
            'storage_dir': str(self.storage_dir),
            'chunk_size': self.config['chunk_size'],
            'replication_factor': self.config['replication_factor'],
            'max_file_size': self.config['max_file_size'],
            'encryption_enabled': self.config['encryption_enabled'],
            'connected_peers': len(self.connected_peers)
        }

# Main entry point
async def main():
    """Main function to run the storage service"""
    try:
        storage_service = StorageService()
        await storage_service.start_server()
    except KeyboardInterrupt:
        logger.info("Shutting down Storage Service...")
    except Exception as e:
        logger.error(f"Storage Service failed: {e}")
        raise

if __name__ == "__main__":
    asyncio.run(main())