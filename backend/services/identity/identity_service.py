#!/usr/bin/env python3
"""
Cloudless Internet - Identity Service
Decentralized identity and authentication management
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
import secrets
import base64
import hmac
import jwt
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.backends import default_backend

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class IdentityType(Enum):
    PERSON = "person"
    DEVICE = "device"
    ORGANIZATION = "organization"
    SERVICE = "service"

class IdentityStatus(Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    REVOKED = "revoked"
    SUSPENDED = "suspended"

class VerificationLevel(Enum):
    NONE = "none"
    BASIC = "basic"
    VERIFIED = "verified"
    CERTIFIED = "certified"

@dataclass
class IdentityProfile:
    id: str
    name: str
    identity_type: IdentityType
    status: IdentityStatus
    public_key: str
    private_key_encrypted: str
    verification_level: VerificationLevel
    attributes: Dict[str, Any]
    created: datetime
    last_active: datetime
    reputation_score: float
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            **asdict(self),
            'identity_type': self.identity_type.value,
            'status': self.status.value,
            'verification_level': self.verification_level.value,
            'created': self.created.isoformat(),
            'last_active': self.last_active.isoformat()
        }

@dataclass
class VerificationRequest:
    id: str
    identity_id: str
    verifier_id: str
    verification_type: str
    evidence: Dict[str, Any]
    status: str
    created: datetime
    expires_at: datetime
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            **asdict(self),
            'created': self.created.isoformat(),
            'expires_at': self.expires_at.isoformat()
        }

@dataclass
class TrustRelationship:
    id: str
    source_id: str
    target_id: str
    trust_level: float  # 0.0 to 1.0
    relationship_type: str  # 'friend', 'business', 'service', etc.
    expires_at: datetime
    created: datetime
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            **asdict(self),
            'expires_at': self.expires_at.isoformat(),
            'created': self.created.isoformat()
        }

class IdentityService:
    def __init__(self, db_path: str = "database/identity_service.db"):
        self.db_path = db_path
        self.identities = {}
        self.active_sessions = {}
        self.trust_network = {}
        self.verification_requests = {}
        self.revocation_list = set()
        
        # Security parameters
        self.jwt_secret = secrets.token_hex(32)
        self.session_timeout = timedelta(hours=24)
        self.verification_expiry = timedelta(days=30)
        
        # Setup database
        self.setup_database()
        
        # Initialize with demo identities
        asyncio.create_task(self.initialize_demo_identities())
    
    def setup_database(self):
        """Initialize identity service database"""
        Path("database").mkdir(exist_ok=True)
        
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS identities (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    identity_type TEXT NOT NULL,
                    status TEXT NOT NULL,
                    public_key TEXT NOT NULL,
                    private_key_encrypted TEXT NOT NULL,
                    verification_level TEXT NOT NULL,
                    attributes TEXT NOT NULL,
                    created TEXT NOT NULL,
                    last_active TEXT NOT NULL,
                    reputation_score REAL NOT NULL,
                    did_document TEXT,
                    revocation_flag BOOLEAN DEFAULT 0
                )
            ''')
            
            conn.execute('''
                CREATE TABLE IF NOT EXISTS verification_requests (
                    id TEXT PRIMARY KEY,
                    identity_id TEXT NOT NULL,
                    verifier_id TEXT NOT NULL,
                    verification_type TEXT NOT NULL,
                    evidence TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    FOREIGN KEY (identity_id) REFERENCES identities (id),
                    FOREIGN KEY (verifier_id) REFERENCES identities (id)
                )
            ''')
            
            conn.execute('''
                CREATE TABLE IF NOT EXISTS trust_relationships (
                    id TEXT PRIMARY KEY,
                    source_id TEXT NOT NULL,
                    target_id TEXT NOT NULL,
                    trust_level REAL NOT NULL,
                    relationship_type TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    created TEXT NOT NULL,
                    FOREIGN KEY (source_id) REFERENCES identities (id),
                    FOREIGN KEY (target_id) REFERENCES identities (id)
                )
            ''')
            
            conn.execute('''
                CREATE TABLE IF NOT EXISTS sessions (
                    session_id TEXT PRIMARY KEY,
                    identity_id TEXT NOT NULL,
                    created TEXT NOT NULL,
                    last_active TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    ip_address TEXT,
                    user_agent TEXT,
                    FOREIGN KEY (identity_id) REFERENCES identities (id)
                )
            ''')
            
            conn.execute('''
                CREATE TABLE IF NOT EXISTS credentials (
                    id TEXT PRIMARY KEY,
                    holder_id TEXT NOT NULL,
                    issuer_id TEXT NOT NULL,
                    credential_type TEXT NOT NULL,
                    claims TEXT NOT NULL,
                    issued_at TEXT NOT NULL,
                    expires_at TEXT,
                    proof TEXT NOT NULL,
                    revoked BOOLEAN DEFAULT 0,
                    FOREIGN KEY (holder_id) REFERENCES identities (id),
                    FOREIGN KEY (issuer_id) REFERENCES identities (id)
                )
            ''')
            
            conn.commit()
    
    async def initialize_demo_identities(self):
        """Initialize with some demo identities for testing"""
        demo_identities = [
            {
                'name': 'Alice Johnson',
                'identity_type': IdentityType.PERSON,
                'attributes': {
                    'email': 'alice@example.com',
                    'location': 'New York, NY',
                    'organization': 'Cloudless Tech Inc.'
                }
            },
            {
                'name': 'Bob Smith',
                'identity_type': IdentityType.PERSON,
                'attributes': {
                    'email': 'bob@example.com',
                    'location': 'San Francisco, CA',
                    'role': 'Network Engineer'
                }
            },
            {
                'name': 'CityMesh Router #1',
                'identity_type': IdentityType.DEVICE,
                'attributes': {
                    'location': 'Downtown',
                    'hardware': 'Raspberry Pi 4',
                    'role': 'Network Gateway'
                }
            },
            {
                'name': 'Emergency Services',
                'identity_type': IdentityType.ORGANIZATION,
                'attributes': {
                    'type': 'Government',
                    'role': 'Emergency Response',
                    'certifications': ['ISO27001', 'SOC2']
                }
            }
        ]
        
        for identity_data in demo_identities:
            await self.create_identity(identity_data)
    
    def generate_keypair(self) -> Tuple[str, str]:
        """Generate RSA keypair"""
        private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=2048,
            backend=default_backend()
        )
        
        # Serialize public key
        public_key = private_key.public_key()
        public_pem = public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        )
        
        # Serialize private key
        private_pem = private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption()
        )
        
        return public_pem.decode('utf-8'), private_pem.decode('utf-8')
    
    def encrypt_private_key(self, private_key: str, passphrase: str = None) -> str:
        """Encrypt private key for secure storage"""
        if not passphrase:
            passphrase = secrets.token_hex(16)
        
        # Simple encryption using base64 encoding (in production, use proper encryption)
        return base64.b64encode(f"{passphrase}:{private_key}".encode()).decode()
    
    async def create_identity(self, identity_data: Dict[str, Any]) -> str:
        """Create a new identity"""
        identity_id = str(uuid.uuid4())
        
        # Generate keypair
        public_key, private_key = self.generate_keypair()
        
        # Encrypt private key
        passphrase = identity_data.get('passphrase')
        private_key_encrypted = self.encrypt_private_key(private_key, passphrase)
        
        # Create identity profile
        identity = IdentityProfile(
            id=identity_id,
            name=identity_data['name'],
            identity_type=identity_data['identity_type'],
            status=IdentityStatus.ACTIVE,
            public_key=public_key,
            private_key_encrypted=private_key_encrypted,
            verification_level=VerificationLevel.BASIC,
            attributes=identity_data.get('attributes', {}),
            created=datetime.now(),
            last_active=datetime.now(),
            reputation_score=1.0
        )
        
        self.identities[identity_id] = identity
        
        # Save to database
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                INSERT INTO identities 
                (id, name, identity_type, status, public_key, private_key_encrypted, 
                 verification_level, attributes, created, last_active, reputation_score)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                identity.id, identity.name, identity.identity_type.value,
                identity.status.value, identity.public_key, identity.private_key_encrypted,
                identity.verification_level.value, json.dumps(identity.attributes),
                identity.created.isoformat(), identity.last_active.isoformat(),
                identity.reputation_score
            ))
            conn.commit()
        
        logger.info(f"✅ Created identity: {identity.name} ({identity_id[:8]})")
        return identity_id
    
    async def authenticate_identity(self, identity_id: str, signature: str, data: str) -> bool:
        """Authenticate an identity using digital signature"""
        try:
            if identity_id not in self.identities:
                return False
            
            identity = self.identities[identity_id]
            if identity.status != IdentityStatus.ACTIVE:
                return False
            
            # Load public key
            public_key = serialization.load_pem_public_key(
                identity.public_key.encode('utf-8'),
                backend=default_backend()
            )
            
            # Verify signature
            signature_bytes = base64.b64decode(signature.encode())
            public_key.verify(
                signature_bytes,
                data.encode('utf-8'),
                padding.PSS(
                    mgf=padding.MGF1(hashes.SHA256()),
                    salt_length=padding.PSS.MAX_LENGTH
                ),
                hashes.SHA256()
            )
            
            # Update last active
            identity.last_active = datetime.now()
            
            logger.info(f"✅ Identity authenticated: {identity_id[:8]}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Authentication failed for {identity_id[:8]}: {str(e)}")
            return False
    
    async def create_session(self, identity_id: str, ip_address: str = None, user_agent: str = None) -> str:
        """Create a new session"""
        session_id = str(uuid.uuid4())
        now = datetime.now()
        
        session_data = {
            'session_id': session_id,
            'identity_id': identity_id,
            'created': now.isoformat(),
            'last_active': now.isoformat(),
            'expires_at': (now + self.session_timeout).isoformat(),
            'ip_address': ip_address,
            'user_agent': user_agent
        }
        
        self.active_sessions[session_id] = session_data
        
        # Save to database
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                INSERT INTO sessions 
                (session_id, identity_id, created, last_active, expires_at, ip_address, user_agent)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                session_id, identity_id, now.isoformat(), now.isoformat(),
                (now + self.session_timeout).isoformat(), ip_address, user_agent
            ))
            conn.commit()
        
        logger.info(f"🔐 Created session for identity: {identity_id[:8]}")
        return session_id
    
    async def validate_session(self, session_id: str) -> Optional[str]:
        """Validate a session and return identity_id if valid"""
        if session_id not in self.active_sessions:
            return None
        
        session_data = self.active_sessions[session_id]
        expires_at = datetime.fromisoformat(session_data['expires_at'])
        
        if datetime.now() > expires_at:
            # Session expired
            del self.active_sessions[session_id]
            
            # Remove from database
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("DELETE FROM sessions WHERE session_id = ?", (session_id,))
                conn.commit()
            
            return None
        
        # Update last active
        session_data['last_active'] = datetime.now().isoformat()
        
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "UPDATE sessions SET last_active = ? WHERE session_id = ?",
                (datetime.now().isoformat(), session_id)
            )
            conn.commit()
        
        return session_data['identity_id']
    
    async def revoke_identity(self, identity_id: str, reason: str = None) -> bool:
        """Revoke an identity"""
        if identity_id not in self.identities:
            return False
        
        identity = self.identities[identity_id]
        identity.status = IdentityStatus.REVOKED
        self.revocation_list.add(identity_id)
        
        # Update database
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "UPDATE identities SET status = ?, revocation_flag = 1 WHERE id = ?",
                (IdentityStatus.REVOKED.value, identity_id)
            )
            conn.commit()
        
        # Invalidate all sessions
        expired_sessions = []
        for session_id, session_data in self.active_sessions.items():
            if session_data['identity_id'] == identity_id:
                expired_sessions.append(session_id)
        
        for session_id in expired_sessions:
            del self.active_sessions[session_id]
        
        logger.info(f"❌ Revoked identity: {identity.name} ({identity_id[:8]})")
        return True
    
    async def create_verification_request(self, identity_id: str, verifier_id: str, 
                                        verification_type: str, evidence: Dict[str, Any]) -> str:
        """Create a new verification request"""
        request_id = str(uuid.uuid4())
        
        verification_request = VerificationRequest(
            id=request_id,
            identity_id=identity_id,
            verifier_id=verifier_id,
            verification_type=verification_type,
            evidence=evidence,
            status='pending',
            created=datetime.now(),
            expires_at=datetime.now() + self.verification_expiry
        )
        
        self.verification_requests[request_id] = verification_request
        
        # Save to database
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                INSERT INTO verification_requests 
                (id, identity_id, verifier_id, verification_type, evidence, status, created, expires_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                request_id, identity_id, verifier_id, verification_type,
                json.dumps(evidence), 'pending', datetime.now().isoformat(),
                (datetime.now() + self.verification_expiry).isoformat()
            ))
            conn.commit()
        
        logger.info(f"✅ Created verification request: {request_id[:8]}")
        return request_id
    
    async def approve_verification(self, request_id: str, verifier_id: str) -> bool:
        """Approve a verification request"""
        if request_id not in self.verification_requests:
            return False
        
        request = self.verification_requests[request_id]
        
        # Verify the verifier has permission
        if verifier_id != request.verifier_id:
            return False
        
        # Update identity verification level
        identity = self.identities[request.identity_id]
        
        if request.verification_type == 'email':
            identity.verification_level = VerificationLevel.VERIFIED
        elif request.verification_type == 'identity_document':
            identity.verification_level = VerificationLevel.CERTIFIED
        
        # Update reputation score
        identity.reputation_score = min(identity.reputation_score + 0.1, 1.0)
        
        # Update status
        request.status = 'approved'
        
        # Update database
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "UPDATE verification_requests SET status = 'approved' WHERE id = ?",
                (request_id,)
            )
            conn.execute(
                "UPDATE identities SET verification_level = ?, reputation_score = ? WHERE id = ?",
                (identity.verification_level.value, identity.reputation_score, request.identity_id)
            )
            conn.commit()
        
        logger.info(f"✅ Approved verification for identity: {identity.name}")
        return True
    
    async def establish_trust(self, source_id: str, target_id: str, trust_level: float,
                            relationship_type: str, duration_days: int = 365) -> str:
        """Establish a trust relationship between identities"""
        relationship_id = str(uuid.uuid4())
        
        trust_relationship = TrustRelationship(
            id=relationship_id,
            source_id=source_id,
            target_id=target_id,
            trust_level=trust_level,
            relationship_type=relationship_type,
            expires_at=datetime.now() + timedelta(days=duration_days),
            created=datetime.now()
        )
        
        # Store in memory
        if source_id not in self.trust_network:
            self.trust_network[source_id] = {}
        self.trust_network[source_id][target_id] = trust_relationship
        
        # Save to database
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                INSERT INTO trust_relationships 
                (id, source_id, target_id, trust_level, relationship_type, expires_at, created)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                relationship_id, source_id, target_id, trust_level, relationship_type,
                trust_relationship.expires_at.isoformat(), trust_relationship.created.isoformat()
            ))
            conn.commit()
        
        logger.info(f"🤝 Established trust relationship: {source_id[:8]} → {target_id[:8]} ({trust_level:.2f})")
        return relationship_id
    
    async def get_identity_info(self, identity_id: str) -> Optional[Dict[str, Any]]:
        """Get public identity information"""
        if identity_id not in self.identities:
            return None
        
        identity = self.identities[identity_id]
        
        # Get trust relationships
        trust_received = []
        trust_given = []
        
        # Trust received (others trust this identity)
        for source_id, relationships in self.trust_network.items():
            for target_id, relationship in relationships.items():
                if target_id == identity_id:
                    trust_received.append({
                        'source_id': source_id,
                        'trust_level': relationship.trust_level,
                        'relationship_type': relationship.relationship_type
                    })
        
        # Trust given (this identity trusts others)
        if identity_id in self.trust_network:
            for target_id, relationship in self.trust_network[identity_id].items():
                trust_given.append({
                    'target_id': target_id,
                    'trust_level': relationship.trust_level,
                    'relationship_type': relationship.relationship_type
                })
        
        return {
            'identity': identity.to_dict(),
            'trust_received': trust_received,
            'trust_given': trust_given,
            'public_profile': {
                'name': identity.name,
                'verification_level': identity.verification_level.value,
                'reputation_score': identity.reputation_score,
                'last_active': identity.last_active.isoformat()
            }
        }
    
    async def get_service_status(self) -> Dict[str, Any]:
        """Get identity service status"""
        total_identities = len(self.identities)
        active_identities = len([i for i in self.identities.values() if i.status == IdentityStatus.ACTIVE])
        verified_identities = len([i for i in self.identities.values() 
                                 if i.verification_level in [VerificationLevel.VERIFIED, VerificationLevel.CERTIFIED]])
        
        return {
            'service_status': 'operational',
            'total_identities': total_identities,
            'active_identities': active_identities,
            'verified_identities': verified_identities,
            'active_sessions': len(self.active_sessions),
            'trust_relationships': sum(len(relationships) for relationships in self.trust_network.values()),
            'revoked_identities': len(self.revocation_list),
            'last_update': datetime.now().isoformat()
        }
    
    async def handle_websocket_message(self, message: str) -> str:
        """Handle incoming WebSocket messages"""
        try:
            data = json.loads(message)
            action = data.get('action')
            
            if action == 'create_identity':
                identity_data = data.get('identity_data', {})
                identity_id = await self.create_identity(identity_data)
                return json.dumps({'success': True, 'identity_id': identity_id})
            
            elif action == 'authenticate':
                identity_id = data['identity_id']
                signature = data['signature']
                data_to_sign = data['data']
                success = await self.authenticate_identity(identity_id, signature, data_to_sign)
                return json.dumps({'success': success})
            
            elif action == 'create_session':
                identity_id = data['identity_id']
                session_id = await self.create_session(
                    identity_id, 
                    data.get('ip_address'),
                    data.get('user_agent')
                )
                return json.dumps({'success': True, 'session_id': session_id})
            
            elif action == 'validate_session':
                session_id = data['session_id']
                identity_id = await self.validate_session(session_id)
                return json.dumps({'success': identity_id is not None, 'identity_id': identity_id})
            
            elif action == 'get_identity':
                identity_id = data['identity_id']
                identity_info = await self.get_identity_info(identity_id)
                return json.dumps({'identity': identity_info})
            
            elif action == 'establish_trust':
                source_id = data['source_id']
                target_id = data['target_id']
                trust_level = data['trust_level']
                relationship_type = data.get('relationship_type', 'general')
                relationship_id = await self.establish_trust(source_id, target_id, trust_level, relationship_type)
                return json.dumps({'success': True, 'relationship_id': relationship_id})
            
            elif action == 'get_status':
                status = await self.get_service_status()
                return json.dumps(status)
            
            else:
                return json.dumps({'error': f'Unknown action: {action}'})
        
        except Exception as e:
            logger.error(f"Error handling WebSocket message: {str(e)}")
            return json.dumps({'error': str(e)})


# Main execution
async def main():
    """Main function for Identity service"""
    identity_service = IdentityService()
    
    logger.info("🆔 Identity Service initialized")
    logger.info(f"👥 Loaded {len(identity_service.identities)} identities")
    
    return identity_service

if __name__ == "__main__":
    asyncio.run(main())