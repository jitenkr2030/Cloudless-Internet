// Cloudless Internet - Shared Utilities

import crypto from 'crypto';
import { createHash, randomBytes } from 'crypto';

// Encryption utilities
export class Encryption {
  static generateKeyPair(): { publicKey: string; privateKey: string } {
    const { publicKey, privateKey } = crypto.generateKeyPairSync('rsa', {
      modulusLength: 2048,
      publicKeyEncoding: { type: 'spki', format: 'pem' },
      privateKeyEncoding: { type: 'pkcs8', format: 'pem' }
    });
    return { publicKey, privateKey };
  }

  static encrypt(data: string, publicKey: string): string {
    const buffer = Buffer.from(data, 'utf8');
    const encrypted = crypto.publicEncrypt(publicKey, buffer);
    return encrypted.toString('base64');
  }

  static decrypt(encryptedData: string, privateKey: string): string {
    const buffer = Buffer.from(encryptedData, 'base64');
    const decrypted = crypto.privateDecrypt(privateKey, buffer);
    return decrypted.toString('utf8');
  }

  static generateAESKey(): Buffer {
    return randomBytes(32); // 256-bit key
  }

  static encryptAES(data: string, key: Buffer): { encrypted: string; iv: string } {
    const iv = randomBytes(16); // 128-bit IV
    const cipher = crypto.createCipheriv('aes-256-cbc', key, iv);
    let encrypted = cipher.update(data, 'utf8', 'hex');
    encrypted += cipher.final('hex');
    return { encrypted, iv: iv.toString('hex') };
  }

  static decryptAES(encryptedData: string, key: Buffer, iv: string): string {
    const decipher = crypto.createDecipheriv('aes-256-cbc', key, Buffer.from(iv, 'hex'));
    let decrypted = decipher.update(encryptedData, 'hex', 'utf8');
    decrypted += decipher.final('utf8');
    return decrypted;
  }
}

// Content ID generation (IPFS-style)
export class ContentIdentifier {
  static async generate(data: string | Buffer): Promise<string> {
    const hash = createHash('sha256').update(data).digest('hex');
    return this.encodeCID(hash);
  }

  static encodeCID(hash: string): string {
    // Simplified CID encoding - in production would use proper IPFS encoding
    const base58 = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz';
    const encoded = this.base58Encode(hash);
    return `bafybeig${encoded}`;
  }

  private static base58Encode(hex: string): string {
    const alphabet = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz';
    if (hex === '0') return '';
    const num = BigInt('0x' + hex);
    let result = '';
    while (num > 0) {
      const remainder = num % BigInt(58);
      result = alphabet[Number(remainder)] + result;
      num = num / BigInt(58);
    }
    return result;
  }
}

// Network topology utilities
export class NetworkTopology {
  static calculateMeshEfficiency(nodes: number, connections: number): number {
    if (nodes <= 1) return 0;
    const maxConnections = (nodes * (nodes - 1)) / 2;
    return Math.min(connections / maxConnections, 1);
  }

  static findOptimalPaths(nodes: Map<string, any>, source: string, target: string): string[] {
    // Dijkstra's algorithm for finding shortest path
    const distances = new Map<string, number>();
    const previous = new Map<string, string | null>();
    const unvisited = new Set<string>(nodes.keys());

    distances.set(source, 0);

    while (unvisited.size > 0) {
      let current: string | null = null;
      let minDistance = Infinity;

      for (const node of unvisited) {
        const distance = distances.get(node) || Infinity;
        if (distance < minDistance) {
          minDistance = distance;
          current = node;
        }
      }

      if (current === null || current === target) break;

      unvisited.delete(current);

      const node = nodes.get(current);
      for (const neighbor of node.connections || []) {
        if (!unvisited.has(neighbor)) continue;

        const edgeWeight = node.connections.filter((c: any) => c.target === neighbor)[0]?.weight || 1;
        const newDistance = (distances.get(current) || 0) + edgeWeight;

        if (newDistance < (distances.get(neighbor) || Infinity)) {
          distances.set(neighbor, newDistance);
          previous.set(neighbor, current);
        }
      }
    }

    // Reconstruct path
    const path: string[] = [];
    let current = target;
    while (current) {
      path.unshift(current);
      current = previous.get(current) || null;
    }

    return path[0] === source ? path : [];
  }

  static isConnected(nodes: Map<string, any>): boolean {
    if (nodes.size === 0) return false;
    
    const visited = new Set<string>();
    const queue = [Array.from(nodes.keys())[0]];

    while (queue.length > 0) {
      const current = queue.shift()!;
      if (visited.has(current)) continue;
      
      visited.add(current);
      const node = nodes.get(current);
      for (const neighbor of node.connections || []) {
        if (!visited.has(neighbor)) {
          queue.push(neighbor);
        }
      }
    }

    return visited.size === nodes.size;
  }
}

// CRDT operations
export class CRDTOperations {
  static generateLamportTimestamp(deviceId: string): { timestamp: number; nodeId: string } {
    return {
      timestamp: Date.now(),
      nodeId: deviceId
    };
  }

  static compareTimestamps(a: { timestamp: number; nodeId: string }, b: { timestamp: number; nodeId: string }): number {
    if (a.timestamp !== b.timestamp) {
      return a.timestamp - b.timestamp;
    }
    return a.nodeId.localeCompare(b.nodeId);
  }

  static mergeSet(base: Set<any>, incoming: Set<any>): Set<any> {
    return new Set([...base, ...incoming]);
  }

  static mergeMap(base: Map<string, any>, incoming: Map<string, any>): Map<string, any> {
    const result = new Map(base);
    for (const [key, value] of incoming) {
      if (!result.has(key) || this.compareTimestamps(value.timestamp, result.get(key).timestamp) > 0) {
        result.set(key, value);
      }
    }
    return result;
  }

  static incrementCounter(counter: number, delta: number): number {
    return counter + delta;
  }
}

// Satellite routing algorithms
export class SatelliteRouting {
  static calculateOrbitalPosition(
    inclination: number,
    longitude: number,
    altitude: number,
    time: Date
  ): { lat: number; lng: number; alt: number } {
    // Simplified orbital calculation - in production would use precise orbital mechanics
    const period = 2 * Math.PI * Math.sqrt(Math.pow(6371 + altitude, 3) / 398600.4418);
    const currentAngle = (2 * Math.PI * (time.getTime() % (period * 1000)) / (period * 1000));
    
    const lat = 0; // Simplified - satellites typically orbit equator or specific inclinations
    const lng = longitude + (currentAngle * 180 / Math.PI);
    const alt = altitude;
    
    return { lat, lng: ((lng + 540) % 360) - 180, alt }; // Normalize to [-180, 180]
  }

  static calculateSignalDelay(distance: number): number {
    // Speed of light in vacuum: 299,792,458 m/s
    return (distance * 1000) / 299792458 * 1000; // Convert to milliseconds
  }

  static findVisibleSatellites(
    satellites: any[],
    observerLat: number,
    observerLng: number
  ): any[] {
    const visible: any[] = [];
    
    for (const satellite of satellites) {
      const distance = this.calculateDistance(
        observerLat,
        observerLng,
        satellite.coverage.center.lat,
        satellite.coverage.center.lng
      );
      
      if (distance <= satellite.coverage.radius) {
        visible.push({
          ...satellite,
          signalDelay: this.calculateSignalDelay(distance * 1000)
        });
      }
    }
    
    return visible.sort((a, b) => a.signalDelay - b.signalDelay);
  }

  private static calculateDistance(lat1: number, lng1: number, lat2: number, lng2: number): number {
    // Haversine formula for calculating great circle distance
    const R = 6371; // Earth's radius in km
    const dLat = this.toRadians(lat2 - lat1);
    const dLng = this.toRadians(lng2 - lng1);
    const a = Math.sin(dLat / 2) * Math.sin(dLat / 2) +
              Math.cos(this.toRadians(lat1)) * Math.cos(this.toRadians(lat2)) *
              Math.sin(dLng / 2) * Math.sin(dLng / 2);
    const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
    return R * c;
  }

  private static toRadians(degrees: number): number {
    return degrees * (Math.PI / 180);
  }
}

// Performance monitoring
export class NetworkMetrics {
  static calculateUptime(nodes: Map<string, any>): number {
    const totalNodes = nodes.size;
    if (totalNodes === 0) return 100;
    
    const onlineNodes = Array.from(nodes.values()).filter(node => node.status === 'online').length;
    return (onlineNodes / totalNodes) * 100;
  }

  static calculateAverageLatency(links: any[]): number {
    if (links.length === 0) return 0;
    
    const totalLatency = links.reduce((sum, link) => sum + link.latency, 0);
    return totalLatency / links.length;
  }

  static calculateTotalBandwidth(nodes: Map<string, any>): number {
    return Array.from(nodes.values()).reduce((sum, node) => {
      return sum + (node.capabilities?.bandwidth || 0);
    }, 0);
  }

  static calculateNetworkResilience(nodes: Map<string, any>, links: any[]): number {
    if (nodes.size <= 2) return 100;
    
    // Calculate node connectivity
    const connectivity = Array.from(nodes.values()).map(node => {
      const nodeConnections = links.filter(link => 
        link.source === node.id || link.target === node.id
      ).length;
      return Math.min(nodeConnections / (nodes.size - 1), 1);
    });
    
    return (connectivity.reduce((sum, conn) => sum + conn, 0) / connectivity.length) * 100;
  }
}

// Event bus for real-time communication
export class EventBus {
  private static listeners = new Map<string, Function[]>();

  static on(event: string, callback: Function): void {
    if (!this.listeners.has(event)) {
      this.listeners.set(event, []);
    }
    this.listeners.get(event)!.push(callback);
  }

  static off(event: string, callback: Function): void {
    const listeners = this.listeners.get(event);
    if (listeners) {
      const index = listeners.indexOf(callback);
      if (index > -1) {
        listeners.splice(index, 1);
      }
    }
  }

  static emit(event: string, data?: any): void {
    const listeners = this.listeners.get(event);
    if (listeners) {
      listeners.forEach(callback => callback(data));
    }
  }

  static clear(): void {
    this.listeners.clear();
  }
}

// Database utilities
export class DatabaseUtils {
  static async createBackup(data: any): Promise<string> {
    const timestamp = new Date().toISOString();
    const backupData = {
      timestamp,
      data: JSON.stringify(data)
    };
    
    const hash = await ContentIdentifier.generate(JSON.stringify(backupData));
    localStorage.setItem(`backup_${hash}`, JSON.stringify(backupData));
    
    return hash;
  }

  static async restoreBackup(hash: string): Promise<any | null> {
    const backupData = localStorage.getItem(`backup_${hash}`);
    if (!backupData) return null;
    
    const parsed = JSON.parse(backupData);
    return JSON.parse(parsed.data);
  }

  static cleanupExpiredData(maxAge: number = 7 * 24 * 60 * 60 * 1000): void {
    const now = Date.now();
    for (let i = 0; i < localStorage.length; i++) {
      const key = localStorage.key(i);
      if (key?.startsWith('backup_')) {
        const data = localStorage.getItem(key);
        if (data) {
          const parsed = JSON.parse(data);
          if (now - new Date(parsed.timestamp).getTime() > maxAge) {
            localStorage.removeItem(key);
          }
        }
      }
    }
  }
}

// Utility functions
export const Utils = {
  formatBytes(bytes: number): string {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB', 'TB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  },

  formatTime(milliseconds: number): string {
    if (milliseconds < 1000) return `${milliseconds.toFixed(0)}ms`;
    if (milliseconds < 60000) return `${(milliseconds / 1000).toFixed(1)}s`;
    return `${(milliseconds / 60000).toFixed(1)}m`;
  },

  generateDeviceId(): string {
    return 'device_' + randomBytes(16).toString('hex');
  },

  isOnline(): boolean {
    return navigator.onLine;
  },

  throttle(func: Function, limit: number): Function {
    let inThrottle: boolean;
    return function(this: any, ...args: any[]) {
      if (!inThrottle) {
        func.apply(this, args);
        inThrottle = true;
        setTimeout(() => inThrottle = false, limit);
      }
    };
  },

  debounce(func: Function, wait: number): Function {
    let timeout: NodeJS.Timeout;
    return function(this: any, ...args: any[]) {
      clearTimeout(timeout);
      timeout = setTimeout(() => func.apply(this, args), wait);
    };
  },

  randomId(): string {
    return randomBytes(16).toString('hex');
  },

  sleep(ms: number): Promise<void> {
    return new Promise(resolve => setTimeout(resolve, ms));
  }
};