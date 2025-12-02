// Cloudless Internet - Shared Types and Interfaces

export interface DeviceNode {
  id: string;
  type: 'mobile' | 'laptop' | 'iot' | 'satellite' | 'router';
  status: 'online' | 'offline' | 'degraded';
  ip: string;
  location: {
    lat: number;
    lng: number;
    altitude?: number;
  };
  capabilities: {
    bandwidth: number; // Mbps
    storage: number; // GB
    compute: number; // TFLOPS
    battery: number; // percentage
  };
  connections: string[]; // connected device IDs
  lastSeen: Date;
  metadata: Record<string, any>;
}

export interface NetworkLink {
  id: string;
  source: string;
  target: string;
  type: 'wifi' | 'bluetooth' | 'satellite' | 'lora' | 'cellular';
  quality: number; // 0-1
  latency: number; // ms
  bandwidth: number; // Mbps
  active: boolean;
}

export interface MeshNetwork {
  id: string;
  name: string;
  nodes: DeviceNode[];
  links: NetworkLink[];
  topology: 'star' | 'mesh' | 'hybrid' | 'satellite';
  createdAt: Date;
  settings: {
    encryption: boolean;
    maxHops: number;
    protocol: 'nostr' | 'matrix' | 'yjs' | 'custom';
  };
}

export interface DecentralizedFile {
  id: string;
  cid: string; // Content ID
  name: string;
  size: number;
  type: string;
  uploadedBy: string;
  uploadedAt: Date;
  chunks: FileChunk[];
  encryption: EncryptionInfo;
  availability: number; // percentage of nodes storing this file
}

export interface FileChunk {
  id: string;
  cid: string;
  size: number;
  hash: string;
  storedBy: string[]; // node IDs storing this chunk
}

export interface EncryptionInfo {
  algorithm: 'AES-256' | 'ChaCha20-Poly1305';
  keyExchange: 'ECDH' | 'RSA';
  metadata: Record<string, any>;
}

export interface CRDTMessage {
  id: string;
  timestamp: Date;
  deviceId: string;
  operation: 'create' | 'update' | 'delete';
  type: 'document' | 'counter' | 'set' | 'map' | 'register';
  data: any;
  conflicts: string[]; // message IDs this conflicts with
}

export interface Identity {
  did: string; // Decentralized Identifier
  publicKey: string;
  encryptedPrivateKey: string;
  profile: {
    name: string;
    avatar?: string;
    bio?: string;
    location?: string;
  };
  connections: string[]; // connected DIDs
  reputation: number;
  lastUpdated: Date;
}

export interface P2PMessage {
  id: string;
  from: string;
  to: string;
  type: 'text' | 'file' | 'voice' | 'video' | 'system';
  content: string;
  timestamp: Date;
  encrypted: boolean;
  replies: string[]; // reply message IDs
  reactions: Record<string, string[]>; // emoji -> user IDs
}

export interface SatelliteNode {
  id: string;
  name: string;
  type: 'leo' | 'meo' | 'geo';
  altitude: number; // km
  inclination: number; // degrees
  longitude: number; // degrees
  coverage: {
    north: number;
    south: number;
    east: number;
    west: number;
  };
  bandwidth: number; // Mbps
  latency: number; // ms
  status: 'operational' | 'maintenance' | 'offline';
  lastContact: Date;
}

export interface EdgeAIModel {
  id: string;
  name: string;
  type: 'nlp' | 'vision' | 'audio' | 'prediction' | 'security';
  modelSize: number; // MB
  inferenceTime: number; // ms
  accuracy: number; // 0-1
  deviceRequirements: {
    minRAM: number; // GB
    minCompute: number; // TFLOPS
  };
  version: string;
  status: 'deployed' | 'training' | 'testing';
}

export interface NetworkMetrics {
  timestamp: Date;
  totalNodes: number;
  onlineNodes: number;
  totalBandwidth: number; // Mbps
  averageLatency: number; // ms
  uptime: number; // percentage
  dataTransferred: number; // MB
  messagesSent: number;
  storageUsed: number; // GB
  computeUtilization: number; // percentage
  satelliteCoverage: number; // percentage
}

export interface EmergencyAlert {
  id: string;
  type: 'natural_disaster' | 'outage' | 'security' | 'medical';
  severity: 'low' | 'medium' | 'high' | 'critical';
  message: string;
  location: {
    lat: number;
    lng: number;
    radius: number; // km
  };
  affectedNodes: string[];
  issuedBy: string;
  issuedAt: Date;
  expiresAt?: Date;
  acknowledgments: string[]; // user IDs who acknowledged
}

export interface AppStore {
  apps: DecentralizedApp[];
  categories: string[];
  featured: string[]; // app IDs
}

export interface DecentralizedApp {
  id: string;
  name: string;
  description: string;
  category: string;
  version: string;
  manifest: {
    permissions: string[];
    capabilities: string[];
    offline: boolean;
    mesh: boolean;
  };
  files: string[]; // file CIDs
  ratings: {
    average: number;
    count: number;
    reviews: Review[];
  };
  developer: string;
  verified: boolean;
}

export interface Review {
  id: string;
  user: string;
  rating: number;
  comment: string;
  timestamp: Date;
  helpful: number; // number of helpful votes
}

export interface MeshRoutingTable {
  nodeId: string;
  routes: RouteEntry[];
  timestamp: Date;
}

export interface RouteEntry {
  destination: string;
  nextHop: string;
  cost: number;
  path: string[];
}

export interface DisasterRecovery {
  mode: 'normal' | 'emergency' | 'outage';
  activeNodes: string[];
  satelliteOnly: boolean;
  bandwidthLimit: number; // Mbps
  priority: 'life_safety' | 'emergency' | 'normal';
  backupNodes: string[];
}