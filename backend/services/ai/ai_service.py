#!/usr/bin/env python3
"""
Cloudless Internet - AI Service
Distributed AI processing and model management
"""

import asyncio
import json
import uuid
import hashlib
import logging
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Set, Optional, Tuple, Any, Union
from dataclasses import dataclass, asdict
from enum import Enum
import websockets
import aiofiles
import sqlite3
import pickle
from pathlib import Path
import io
import base64
import re

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ModelType(Enum):
    NLP = "nlp"
    VISION = "vision"
    AUDIO = "audio"
    SECURITY = "security"
    PREDICTION = "prediction"
    COMPRESSION = "compression"

class ModelStatus(Enum):
    LOADING = "loading"
    READY = "ready"
    PROCESSING = "processing"
    ERROR = "error"

@dataclass
class AIModel:
    id: str
    name: str
    type: ModelType
    version: str
    size_mb: float
    parameters: Dict[str, Any]
    status: ModelStatus
    created: datetime
    last_used: datetime
    performance_metrics: Dict[str, float]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            **asdict(self),
            'type': self.type.value,
            'status': self.status.value,
            'created': self.created.isoformat(),
            'last_used': self.last_used.isoformat()
        }

@dataclass
class AIRequest:
    id: str
    model_id: str
    input_data: Dict[str, Any]
    input_type: str
    priority: int  # 1=high, 2=normal, 3=low
    timeout: int
    created: datetime
    source_node: str
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            **asdict(self),
            'created': self.created.isoformat()
        }

@dataclass
class AIResponse:
    request_id: str
    success: bool
    output_data: Optional[Dict[str, Any]]
    error_message: Optional[str]
    processing_time: float
    confidence_score: float
    created: datetime
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            **asdict(self),
            'created': self.created.isoformat()
        }

class AIService:
    def __init__(self, db_path: str = "database/ai_service.db"):
        self.db_path = db_path
        self.models = {}
        self.request_queue = asyncio.Queue()
        self.active_requests = {}
        self.node_capabilities = {}
        self.performance_history = []
        self.loaded_models = {}
        
        # Setup database
        self.setup_database()
        
        # Load default models
        asyncio.create_task(self.load_default_models())
    
    def setup_database(self):
        """Initialize AI service database"""
        Path("database").mkdir(exist_ok=True)
        
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS ai_models (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    type TEXT NOT NULL,
                    version TEXT NOT NULL,
                    size_mb REAL NOT NULL,
                    parameters TEXT,
                    status TEXT NOT NULL,
                    created TEXT NOT NULL,
                    last_used TEXT NOT NULL,
                    performance_metrics TEXT,
                    model_data BLOB
                )
            ''')
            
            conn.execute('''
                CREATE TABLE IF NOT EXISTS ai_requests (
                    id TEXT PRIMARY KEY,
                    model_id TEXT NOT NULL,
                    input_data TEXT NOT NULL,
                    input_type TEXT NOT NULL,
                    priority INTEGER NOT NULL,
                    timeout INTEGER NOT NULL,
                    created TEXT NOT NULL,
                    source_node TEXT NOT NULL,
                    status TEXT NOT NULL,
                    completed_at TEXT,
                    result TEXT
                )
            ''')
            
            conn.execute('''
                CREATE TABLE IF NOT EXISTS ai_responses (
                    id TEXT PRIMARY KEY,
                    request_id TEXT NOT NULL,
                    success BOOLEAN NOT NULL,
                    output_data TEXT,
                    error_message TEXT,
                    processing_time REAL NOT NULL,
                    confidence_score REAL NOT NULL,
                    created TEXT NOT NULL
                )
            ''')
            
            conn.commit()
    
    async def load_default_models(self):
        """Load default AI models"""
        default_models = [
            {
                'name': 'text-embedding-v1',
                'type': ModelType.NLP,
                'size_mb': 125.0,
                'parameters': {'dimensions': 768, 'max_tokens': 512}
            },
            {
                'name': 'image-classifier-v1', 
                'type': ModelType.VISION,
                'size_mb': 89.5,
                'parameters': {'input_size': 224, 'num_classes': 1000}
            },
            {
                'name': 'audio-transcriber-v1',
                'type': ModelType.AUDIO, 
                'size_mb': 156.2,
                'parameters': {'sample_rate': 16000, 'languages': ['en', 'es', 'fr']}
            },
            {
                'name': 'security-anomaly-v1',
                'type': ModelType.SECURITY,
                'size_mb': 45.8,
                'parameters': {'sensitivity': 0.85, 'features': 128}
            },
            {
                'name': 'predictive-analytics-v1',
                'type': ModelType.PREDICTION,
                'size_mb': 234.1,
                'parameters': {'lookback_days': 30, 'prediction_days': 7}
            }
        ]
        
        for model_config in default_models:
            await self.register_model(model_config)
    
    async def register_model(self, model_config: Dict[str, Any]) -> str:
        """Register a new AI model"""
        model_id = str(uuid.uuid4())
        
        model = AIModel(
            id=model_id,
            name=model_config['name'],
            type=ModelType(model_config['type']),
            version=model_config.get('version', '1.0.0'),
            size_mb=model_config['size_mb'],
            parameters=model_config.get('parameters', {}),
            status=ModelStatus.READY,
            created=datetime.now(),
            last_used=datetime.now(),
            performance_metrics={}
        )
        
        self.models[model_id] = model
        
        # Save to database
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                INSERT OR REPLACE INTO ai_models 
                (id, name, type, version, size_mb, parameters, status, created, last_used, performance_metrics)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                model.id, model.name, model.type.value, model.version,
                model.size_mb, json.dumps(model.parameters), model.status.value,
                model.created.isoformat(), model.last_used.isoformat(),
                json.dumps(model.performance_metrics)
            ))
            conn.commit()
        
        logger.info(f"✅ Registered AI model: {model.name} ({model_id[:8]})")
        return model_id
    
    async def process_request(self, request: AIRequest) -> AIResponse:
        """Process an AI inference request"""
        start_time = datetime.now()
        
        try:
            # Get model
            if request.model_id not in self.models:
                raise ValueError(f"Model not found: {request.model_id}")
            
            model = self.models[request.model_id]
            if model.status != ModelStatus.READY:
                raise ValueError(f"Model not ready: {model.status}")
            
            # Simulate AI processing based on model type
            output_data = await self.run_inference(model, request.input_data, request.input_type)
            
            processing_time = (datetime.now() - start_time).total_seconds()
            
            # Update model metrics
            model.last_used = datetime.now()
            model.performance_metrics['total_requests'] = model.performance_metrics.get('total_requests', 0) + 1
            model.performance_metrics['average_latency'] = (
                (model.performance_metrics.get('average_latency', 0) * 
                 model.performance_metrics.get('total_requests', 1) + processing_time) / 
                model.performance_metrics['total_requests']
            )
            
            response = AIResponse(
                request_id=request.id,
                success=True,
                output_data=output_data,
                error_message=None,
                processing_time=processing_time,
                confidence_score=np.random.uniform(0.8, 0.99),  # Simulated confidence
                created=datetime.now()
            )
            
            logger.info(f"✅ AI request processed: {request.id[:8]} ({processing_time:.2f}s)")
            
        except Exception as e:
            processing_time = (datetime.now() - start_time).total_seconds()
            response = AIResponse(
                request_id=request.id,
                success=False,
                output_data=None,
                error_message=str(e),
                processing_time=processing_time,
                confidence_score=0.0,
                created=datetime.now()
            )
            
            logger.error(f"❌ AI request failed: {request.id[:8]} - {str(e)}")
        
        # Save response to database
        await self.save_response(response)
        
        return response
    
    async def run_inference(self, model: AIModel, input_data: Dict[str, Any], input_type: str) -> Dict[str, Any]:
        """Run AI inference based on model type"""
        if model.type == ModelType.NLP:
            return await self.run_nlp_inference(model, input_data, input_type)
        elif model.type == ModelType.VISION:
            return await self.run_vision_inference(model, input_data, input_type)
        elif model.type == ModelType.AUDIO:
            return await self.run_audio_inference(model, input_data, input_type)
        elif model.type == ModelType.SECURITY:
            return await self.run_security_inference(model, input_data, input_type)
        elif model.type == ModelType.PREDICTION:
            return await self.run_prediction_inference(model, input_data, input_type)
        else:
            raise ValueError(f"Unsupported model type: {model.type}")
    
    async def run_nlp_inference(self, model: AIModel, input_data: Dict[str, Any], input_type: str) -> Dict[str, Any]:
        """Run NLP model inference"""
        text = input_data.get('text', '')
        
        # Simulate text analysis
        word_count = len(text.split())
        char_count = len(text)
        
        # Simple sentiment analysis simulation
        positive_words = ['good', 'great', 'excellent', 'amazing', 'wonderful', 'fantastic', 'love', 'like']
        negative_words = ['bad', 'terrible', 'awful', 'hate', 'dislike', 'horrible', 'worst', 'boring']
        
        positive_count = sum(1 for word in positive_words if word in text.lower())
        negative_count = sum(1 for word in negative_words if word in text.lower())
        
        sentiment_score = (positive_count - negative_count) / max(word_count, 1)
        
        # Extract keywords
        words = text.lower().split()
        word_freq = {}
        for word in words:
            if len(word) > 3:  # Filter short words
                word_freq[word] = word_freq.get(word, 0) + 1
        
        top_keywords = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)[:10]
        
        return {
            'text': text,
            'sentiment': {
                'score': sentiment_score,
                'label': 'positive' if sentiment_score > 0.1 else 'negative' if sentiment_score < -0.1 else 'neutral',
                'confidence': abs(sentiment_score)
            },
            'analysis': {
                'word_count': word_count,
                'character_count': char_count,
                'average_word_length': char_count / max(word_count, 1),
                'keywords': dict(top_keywords)
            }
        }
    
    async def run_vision_inference(self, model: AIModel, input_data: Dict[str, Any], input_type: str) -> Dict[str, Any]:
        """Run computer vision model inference"""
        image_data = input_data.get('image', '')
        image_size = input_data.get('size', 'unknown')
        
        # Simulate image analysis
        if input_type == 'base64':
            try:
                # Decode base64 to get image size estimation
                decoded_size = len(base64.b64decode(image_data))
                estimated_pixels = decoded_size * 6  # Rough estimation
            except:
                estimated_pixels = 1000000  # Default estimate
        else:
            estimated_pixels = input_data.get('estimated_pixels', 1000000)
        
        # Simulate object detection
        detected_objects = [
            {'class': 'person', 'confidence': 0.95, 'bbox': [100, 100, 200, 300]},
            {'class': 'car', 'confidence': 0.87, 'bbox': [300, 250, 500, 350]}
        ]
        
        # Simulate scene classification
        scenes = ['outdoor', 'urban', 'daytime', 'busy']
        scene_probs = [0.7, 0.8, 0.9, 0.6]
        
        return {
            'objects': detected_objects,
            'scene': {
                'primary': 'urban',
                'confidence': 0.82,
                'all_scores': dict(zip(scenes, scene_probs))
            },
            'image_info': {
                'estimated_pixels': estimated_pixels,
                'format': input_type,
                'analyzed_at': datetime.now().isoformat()
            }
        }
    
    async def run_audio_inference(self, model: AIModel, input_data: Dict[str, Any], input_type: str) -> Dict[str, Any]:
        """Run audio processing model inference"""
        audio_data = input_data.get('audio', '')
        duration = input_data.get('duration', 10.0)  # seconds
        
        # Simulate speech-to-text
        transcripts = [
            "Hello, this is a test of the audio processing system.",
            "The weather today is quite nice for a walk in the park.",
            "Thank you for using the cloudless internet platform."
        ]
        
        selected_transcript = np.random.choice(transcripts)
        
        # Simulate language detection
        languages = ['en', 'es', 'fr', 'de', 'zh']
        language_probs = [0.8, 0.1, 0.05, 0.03, 0.02]
        detected_language = np.random.choice(languages, p=language_probs)
        
        # Simulate speaker identification
        speakers = ['speaker_1', 'speaker_2', 'speaker_3']
        speaker_diarization = [
            {'start': 0, 'end': 5.2, 'speaker': 'speaker_1'},
            {'start': 5.2, 'end': 8.7, 'speaker': 'speaker_2'},
            {'start': 8.7, 'end': 10.0, 'speaker': 'speaker_1'}
        ]
        
        return {
            'transcript': selected_transcript,
            'language': {
                'detected': detected_language,
                'confidence': 0.92
            },
            'speakers': speaker_diarization,
            'audio_info': {
                'duration': duration,
                'sample_rate': 16000,
                'format': 'wav'
            }
        }
    
    async def run_security_inference(self, model: AIModel, input_data: Dict[str, Any], input_type: str) -> Dict[str, Any]:
        """Run security/anomaly detection model inference"""
        if input_type == 'network':
            # Network traffic analysis
            ip_addresses = input_data.get('ip_addresses', [])
            ports = input_data.get('ports', [])
            protocols = input_data.get('protocols', [])
            
            # Simulate anomaly scoring
            anomalies = []
            for ip in ip_addresses:
                if '192.168.1.100' in ip:  # Simulate suspicious IP
                    anomalies.append({
                        'type': 'suspicious_ip',
                        'source': ip,
                        'score': 0.89,
                        'description': 'IP address from known threat list'
                    })
            
            risk_score = min(len(anomalies) * 0.3, 1.0)
            
        elif input_type == 'file':
            # File security analysis
            file_hash = input_data.get('file_hash', '')
            file_size = input_data.get('file_size', 0)
            
            risk_score = np.random.uniform(0.1, 0.3)  # Most files are safe
            anomalies = []
            
            if file_size > 100 * 1024 * 1024:  # Large file
                anomalies.append({
                    'type': 'large_file',
                    'description': 'Unusually large file size',
                    'score': 0.6
                })
        
        return {
            'risk_score': risk_score,
            'anomalies': anomalies,
            'recommendations': [
                'Monitor suspicious IP addresses',
                'Update security rules',
                'Implement additional filtering'
            ] if risk_score > 0.5 else ['System appears normal'],
            'analysis_time': datetime.now().isoformat()
        }
    
    async def run_prediction_inference(self, model: AIModel, input_data: Dict[str, Any], input_type: str) -> Dict[str, Any]:
        """Run predictive analytics model inference"""
        metric_name = input_data.get('metric', 'network_usage')
        historical_data = input_data.get('historical_data', [])
        prediction_days = input_data.get('prediction_days', 7)
        
        # Simple trend analysis
        if len(historical_data) >= 2:
            trend = 'increasing' if historical_data[-1] > historical_data[-2] else 'decreasing'
            trend_strength = abs(historical_data[-1] - historical_data[-2]) / max(historical_data[-2], 1)
        else:
            trend = 'stable'
            trend_strength = 0.0
        
        # Generate predictions
        predictions = []
        base_value = historical_data[-1] if historical_data else 100
        volatility = 0.1
        
        for day in range(1, prediction_days + 1):
            predicted_value = base_value * (1 + (day * 0.02 * (1 if trend == 'increasing' else -1)))
            noise = np.random.normal(0, volatility * base_value)
            predictions.append({
                'day': day,
                'predicted_value': predicted_value + noise,
                'confidence': 0.8 - (day * 0.05)  # Decreasing confidence over time
            })
        
        return {
            'metric': metric_name,
            'current_trend': {
                'direction': trend,
                'strength': trend_strength
            },
            'predictions': predictions,
            'summary': {
                'expected_change': f"{trend} over next {prediction_days} days",
                'confidence': 0.75
            }
        }
    
    async def save_response(self, response: AIResponse):
        """Save AI response to database"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                INSERT INTO ai_responses 
                (request_id, success, output_data, error_message, processing_time, confidence_score, created)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                response.request_id, response.success, 
                json.dumps(response.output_data) if response.output_data else None,
                response.error_message, response.processing_time, 
                response.confidence_score, response.created.isoformat()
            ))
            conn.commit()
    
    async def get_model_status(self) -> Dict[str, Any]:
        """Get status of all AI models"""
        return {
            'total_models': len(self.models),
            'ready_models': len([m for m in self.models.values() if m.status == ModelStatus.READY]),
            'models': {model_id: model.to_dict() for model_id, model in self.models.items()},
            'service_status': 'operational',
            'last_update': datetime.now().isoformat()
        }
    
    async def get_performance_metrics(self) -> Dict[str, Any]:
        """Get AI service performance metrics"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Total requests
            cursor.execute("SELECT COUNT(*) FROM ai_responses")
            total_requests = cursor.fetchone()[0]
            
            # Success rate
            cursor.execute("SELECT COUNT(*) FROM ai_responses WHERE success = 1")
            successful_requests = cursor.fetchone()[0]
            success_rate = successful_requests / max(total_requests, 1)
            
            # Average processing time
            cursor.execute("SELECT AVG(processing_time) FROM ai_responses WHERE success = 1")
            avg_processing_time = cursor.fetchone()[0] or 0.0
            
            # Average confidence score
            cursor.execute("SELECT AVG(confidence_score) FROM ai_responses WHERE success = 1")
            avg_confidence = cursor.fetchone()[0] or 0.0
        
        return {
            'total_requests': total_requests,
            'success_rate': success_rate,
            'average_processing_time': avg_processing_time,
            'average_confidence': avg_confidence,
            'active_models': len([m for m in self.models.values() if m.status == ModelStatus.READY])
        }
    
    async def handle_websocket_message(self, message: str) -> str:
        """Handle incoming WebSocket messages"""
        try:
            data = json.loads(message)
            action = data.get('action')
            
            if action == 'process_request':
                request = AIRequest(
                    id=data['request_id'],
                    model_id=data['model_id'],
                    input_data=data['input_data'],
                    input_type=data['input_type'],
                    priority=data.get('priority', 2),
                    timeout=data.get('timeout', 30),
                    created=datetime.now(),
                    source_node=data.get('source_node', 'unknown')
                )
                
                response = await self.process_request(request)
                return json.dumps(response.to_dict())
            
            elif action == 'get_status':
                status = await self.get_model_status()
                return json.dumps(status)
            
            elif action == 'get_metrics':
                metrics = await self.get_performance_metrics()
                return json.dumps(metrics)
            
            else:
                return json.dumps({'error': f'Unknown action: {action}'})
        
        except Exception as e:
            logger.error(f"Error handling WebSocket message: {str(e)}")
            return json.dumps({'error': str(e)})


# Main execution
async def main():
    """Main function for AI service"""
    ai_service = AIService()
    
    logger.info("🧠 AI Service initialized")
    logger.info(f"📊 Loaded {len(ai_service.models)} models")
    
    # Start WebSocket server
    import uvicorn
    logger.info("🚀 AI Service ready")
    
    return ai_service

if __name__ == "__main__":
    asyncio.run(main())