#!/usr/bin/env python3
"""
Cloudless Internet - Main Server
Coordinates all microservices and provides unified API
"""

import asyncio
import json
import logging
import signal
import sys
from datetime import datetime
from typing import Dict, List, Optional, Any
from pathlib import Path
import websockets
import uvicorn
from fastapi import FastAPI, WebSocket, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import argparse

# Import services
from services.network.network_service import NetworkService
from services.p2p.p2p_service import P2PService
from services.storage.storage_service import StorageService
from services.monitoring.monitoring_service import MonitoringService
from services.ai.ai_service import AIService
from services.identity.identity_service import IdentityService

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class CloudlessInternetServer:
    """Main server coordinating all Cloudless Internet services"""
    
    def __init__(self, host: str = "localhost", port: int = 8080):
        self.host = host
        self.port = port
        
        # Initialize services
        self.network_service = NetworkService("database/network.db")
        self.p2p_service = P2PService("database/p2p.db")
        self.storage_service = StorageService("database/storage.db")
        self.monitoring_service = MonitoringService("database/monitoring.db")
        self.ai_service = AIService("database/ai.db")
        self.identity_service = IdentityService("database/identity.db")
        
        # Connected WebSocket clients
        self.connected_clients: Dict[str, WebSocket] = {}
        
        # FastAPI app
        self.app = self.create_fastapi_app()
        
        # Server state
        self.is_running = False
        
    def create_fastapi_app(self) -> FastAPI:
        """Create FastAPI application with routes"""
        app = FastAPI(
            title="🌩️ Cloudless Internet API",
            description="Decentralized, Serverless, Always-On Network Platform",
            version="1.0.0"
        )
        
        # Add CORS middleware
        app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
        
        # API Routes
        @app.get("/")
        async def root():
            return {
                "name": "🌩️ Cloudless Internet",
                "version": "1.0.0",
                "status": "running",
                "services": {
                    "network": "active",
                    "p2p": "active", 
                    "storage": "active",
                    "monitoring": "active",
                    "ai": "active",
                    "identity": "active"
                },
                "endpoints": {
                    "network": "/api/network",
                    "p2p": "/api/p2p", 
                    "storage": "/api/storage",
                    "monitoring": "/api/monitoring",
                    "ai": "/api/ai",
                    "identity": "/api/identity"
                }
            }
        
        @app.get("/api/network/status")
        async def get_network_status():
            try:
                metrics = await self.network_service.get_network_metrics()
                return {
                    "status": "success",
                    "metrics": metrics,
                    "nodes": len(self.network_service.nodes),
                    "links": len(self.network_service.links)
                }
            except Exception as e:
                raise HTTPException(status_code=500, detail=str(e))
        
        @app.post("/api/network/nodes")
        async def register_node(node_data: Dict[str, Any]):
            try:
                node_id = await self.network_service.register_node(node_data)
                return {"status": "success", "node_id": node_id}
            except Exception as e:
                raise HTTPException(status_code=500, detail=str(e))
        
        @app.post("/api/p2p/messages")
        async def send_p2p_message(message_data: Dict[str, Any]):
            try:
                message_id = await self.p2p_service.send_message(**message_data)
                return {"status": "success", "message_id": message_id}
            except Exception as e:
                raise HTTPException(status_code=500, detail=str(e))
        
        @app.get("/api/p2p/messages")
        async def get_p2p_messages():
            try:
                messages = await self.p2p_service.db.load_messages(limit=50)
                return {
                    "status": "success",
                    "messages": [msg.to_dict() for msg in messages]
                }
            except Exception as e:
                raise HTTPException(status_code=500, detail=str(e))
        
        @app.post("/api/storage/files")
        async def upload_file(file_data: Dict[str, Any]):
            try:
                import base64
                file_bytes = base64.b64decode(file_data["content"])
                result = await self.storage_service.store_file(
                    file_bytes, 
                    file_data["filename"], 
                    file_data.get("uploader_id", "anonymous")
                )
                return {"status": "success", "result": result}
            except Exception as e:
                raise HTTPException(status_code=500, detail=str(e))
        
        @app.get("/api/storage/files")
        async def list_files():
            try:
                files = await self.storage_service.list_files()
                return {"status": "success", "files": files}
            except Exception as e:
                raise HTTPException(status_code=500, detail=str(e))
        
        @app.get("/api/monitoring/metrics")
        async def get_monitoring_metrics():
            try:
                analytics = await self.monitoring_service.get_analytics()
                return {"status": "success", "analytics": analytics}
            except Exception as e:
                raise HTTPException(status_code=500, detail=str(e))
        
        @app.get("/api/monitoring/alerts")
        async def get_alerts():
            try:
                alerts = await self.monitoring_service.db.load_alerts(limit=50)
                return {
                    "status": "success", 
                    "alerts": [alert.to_dict() for alert in alerts]
                }
            except Exception as e:
                raise HTTPException(status_code=500, detail=str(e))
        
        @app.get("/api/ai/status")
        async def get_ai_status():
            try:
                status = await self.ai_service.get_model_status()
                return {
                    "status": "success",
                    "ai_status": status
                }
            except Exception as e:
                raise HTTPException(status_code=500, detail=str(e))
        
        @app.get("/api/ai/metrics")
        async def get_ai_metrics():
            try:
                metrics = await self.ai_service.get_performance_metrics()
                return {
                    "status": "success",
                    "ai_metrics": metrics
                }
            except Exception as e:
                raise HTTPException(status_code=500, detail=str(e))
        
        @app.get("/api/identity/status")
        async def get_identity_status():
            try:
                status = await self.identity_service.get_service_status()
                return {
                    "status": "success",
                    "identity_status": status
                }
            except Exception as e:
                raise HTTPException(status_code=500, detail=str(e))
        
        @app.get("/api/identity/identities")
        async def list_identities():
            try:
                identities = [
                    identity.to_dict() 
                    for identity in self.identity_service.identities.values()
                ]
                return {
                    "status": "success",
                    "identities": identities
                }
            except Exception as e:
                raise HTTPException(status_code=500, detail=str(e))
        
        @app.get("/api/status")
        async def get_overall_status():
            try:
                return {
                    "status": "success",
                    "timestamp": datetime.now().isoformat(),
                    "services": {
                        "network": {
                            "status": "running",
                            "nodes": len(self.network_service.nodes),
                            "links": len(self.network_service.links)
                        },
                        "p2p": {
                            "status": "running",
                            "connected_peers": len(self.p2p_service.connected_peers),
                            "messages": len(await self.p2p_service.db.load_messages(limit=1))
                        },
                        "storage": {
                            "status": "running",
                            "files": len(await self.storage_service.list_files())
                        },
                        "monitoring": {
                            "status": "running",
                            "active_alerts": len(self.monitoring_service.active_alerts),
                            "connected_clients": len(self.monitoring_service.connected_clients)
                        },
                        "ai": {
                            "status": "running",
                            "models": len(self.ai_service.models),
                            "loaded_models": len(self.ai_service.loaded_models)
                        },
                        "identity": {
                            "status": "running",
                            "identities": len(self.identity_service.identities),
                            "active_sessions": len(self.identity_service.active_sessions)
                        }
                    }
                }
            except Exception as e:
                raise HTTPException(status_code=500, detail=str(e))
        
        # WebSocket endpoint for real-time updates
        @app.websocket("/ws")
        async def websocket_endpoint(websocket: WebSocket):
            await websocket.accept()
            client_id = f"client_{len(self.connected_clients)}"
            self.connected_clients[client_id] = websocket
            
            try:
                # Send initial status
                await websocket.send_json({
                    "type": "connected",
                    "client_id": client_id,
                    "timestamp": datetime.now().isoformat()
                })
                
                # Keep connection alive and handle messages
                while True:
                    try:
                        data = await websocket.receive_json()
                        await self.handle_websocket_message(websocket, client_id, data)
                    except json.JSONDecodeError:
                        await websocket.send_json({"type": "error", "message": "Invalid JSON"})
                    except Exception as e:
                        logger.error(f"WebSocket error for {client_id}: {e}")
                        break
                        
            except Exception as e:
                logger.error(f"WebSocket connection error: {e}")
            finally:
                self.connected_clients.pop(client_id, None)
                logger.info(f"Client {client_id} disconnected")
        
        return app
    
    async def handle_websocket_message(self, websocket: WebSocket, client_id: str, data: Dict[str, Any]):
        """Handle incoming WebSocket messages"""
        message_type = data.get("type")
        
        try:
            if message_type == "ping":
                await websocket.send_json({"type": "pong", "timestamp": datetime.now().isoformat()})
            
            elif message_type == "get_status":
                status = await self.get_overall_status()
                await websocket.send_json({"type": "status", "data": status})
            
            elif message_type == "subscribe_updates":
                # Subscribe to real-time updates
                await websocket.send_json({
                    "type": "subscribed",
                    "channels": ["network", "p2p", "storage", "monitoring", "ai", "identity"]
                })
            
            elif message_type == "ai_request":
                # Route to AI service
                ai_response = await self.ai_service.handle_websocket_message(json.dumps(data))
                await websocket.send_json({"type": "ai_response", "data": json.loads(ai_response)})
            
            elif message_type == "identity_request":
                # Route to Identity service
                identity_response = await self.identity_service.handle_websocket_message(json.dumps(data))
                await websocket.send_json({"type": "identity_response", "data": json.loads(identity_response)})
            
            else:
                await websocket.send_json({
                    "type": "error", 
                    "message": f"Unknown message type: {message_type}"
                })
                
        except Exception as e:
            await websocket.send_json({
                "type": "error",
                "message": str(e)
            })
    
    async def broadcast_to_clients(self, message: Dict[str, Any]):
        """Broadcast message to all connected WebSocket clients"""
        if not self.connected_clients:
            return
        
        message_json = json.dumps(message)
        disconnected_clients = []
        
        for client_id, websocket in list(self.connected_clients.items()):
            try:
                await websocket.send_text(message_json)
            except Exception:
                disconnected_clients.append(client_id)
        
        # Remove disconnected clients
        for client_id in disconnected_clients:
            self.connected_clients.pop(client_id, None)
    
    async def start_all_services(self):
        """Start all microservices"""
        try:
            logger.info("🚀 Starting Cloudless Internet Platform...")
            
            # Start individual services in background
            tasks = []
            
            # Network service (WebSocket on port 8080)
            tasks.append(asyncio.create_task(
                self.network_service.start_server(self.host, self.port)
            ))
            
            # P2P service (WebSocket on port 8081)
            tasks.append(asyncio.create_task(
                self.p2p_service.start_server(self.host, 8081)
            ))
            
            # Storage service (WebSocket on port 8082)
            tasks.append(asyncio.create_task(
                self.storage_service.start_server(self.host, 8082)
            ))
            
            # Monitoring service (WebSocket on port 8083)
            tasks.append(asyncio.create_task(
                self.monitoring_service.start_server(self.host, 8083)
            ))
            
            self.is_running = True
            logger.info("✅ All services started successfully")
            
            # Run FastAPI server (main thread)
            config = uvicorn.Config(
                self.app,
                host=self.host,
                port=self.port + 10,  # Use different port for FastAPI
                log_level="info"
            )
            server = uvicorn.Server(config)
            
            # Run FastAPI in a separate task
            api_task = asyncio.create_task(server.serve())
            tasks.append(api_task)
            
            logger.info(f"🌐 FastAPI server starting on {self.host}:{self.port + 10}")
            logger.info(f"📡 WebSocket endpoints:")
            logger.info(f"   Network: ws://{self.host}:{self.port}/ws")
            logger.info(f"   P2P: ws://{self.host}:8081")
            logger.info(f"   Storage: ws://{self.host}:8082")
            logger.info(f"   Monitoring: ws://{self.host}:8083")
            
            # Wait for all tasks
            await asyncio.gather(*tasks, return_exceptions=True)
            
        except Exception as e:
            logger.error(f"Failed to start services: {e}")
            raise
    
    async def shutdown(self):
        """Shutdown all services gracefully"""
        logger.info("🛑 Shutting down Cloudless Internet Platform...")
        
        self.is_running = False
        
        # Close WebSocket connections
        for websocket in self.connected_clients.values():
            try:
                await websocket.close()
            except Exception:
                pass
        
        logger.info("✅ All services shutdown complete")
    
    def setup_signal_handlers(self):
        """Setup signal handlers for graceful shutdown"""
        def signal_handler(signum, frame):
            logger.info(f"Received signal {signum}")
            asyncio.create_task(self.shutdown())
            sys.exit(0)
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)

# CLI interface
def create_cli():
    """Create command-line interface"""
    parser = argparse.ArgumentParser(description="🌩️ Cloudless Internet Platform")
    parser.add_argument("--host", default="localhost", help="Host to bind to")
    parser.add_argument("--port", type=int, default=8080, help="Port to bind to")
    parser.add_argument("--demo", action="store_true", help="Run with demo data")
    parser.add_argument("--verbose", "-v", action="store_true", help="Enable verbose logging")
    
    return parser

def main():
    """Main entry point"""
    parser = create_cli()
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    try:
        # Create and start server
        server = CloudlessInternetServer(args.host, args.port)
        server.setup_signal_handlers()
        
        # Run the platform
        asyncio.run(server.start_all_services())
        
    except KeyboardInterrupt:
        logger.info("👋 Goodbye!")
    except Exception as e:
        logger.error(f"💥 Fatal error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()