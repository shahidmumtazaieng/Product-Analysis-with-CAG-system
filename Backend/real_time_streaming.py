"""
Real-time Streaming System
Implements WebSocket and Server-Sent Events for real-time analysis updates and conversation streaming
"""

import asyncio
import json
import logging
from typing import Dict, Any, List, Optional, Set, Callable
from datetime import datetime
from enum import Enum
from dataclasses import dataclass, asdict
import uuid

import websockets
from websockets.exceptions import ConnectionClosed, WebSocketException
from pydantic import BaseModel

logger = logging.getLogger(__name__)


class StreamEventType(str, Enum):
    """Types of streaming events"""
    CONVERSATION_MESSAGE = "conversation_message"
    ANALYSIS_UPDATE = "analysis_update"
    SCRAPING_PROGRESS = "scraping_progress"
    DATA_REFRESH = "data_refresh"
    AGENT_THINKING = "agent_thinking"
    ERROR = "error"
    CONNECTION_STATUS = "connection_status"
    HEARTBEAT = "heartbeat"


class StreamingRole(str, Enum):
    """Roles in streaming conversation"""
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"
    AGENT = "agent"


@dataclass
class StreamEvent:
    """Individual streaming event"""
    event_id: str
    event_type: StreamEventType
    timestamp: datetime
    session_id: str
    user_id: str
    data: Dict[str, Any]
    metadata: Dict[str, Any] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return {
            "event_id": self.event_id,
            "event_type": self.event_type,
            "timestamp": self.timestamp.isoformat(),
            "session_id": self.session_id,
            "user_id": self.user_id,
            "data": self.data,
            "metadata": self.metadata or {}
        }


@dataclass
class ConversationMessage:
    """Streaming conversation message"""
    message_id: str
    role: StreamingRole
    content: str
    partial: bool = False
    complete: bool = False
    sources: List[Dict[str, Any]] = None
    analytics_data: Dict[str, Any] = None
    
    def to_event_data(self) -> Dict[str, Any]:
        """Convert to event data format"""
        return {
            "message_id": self.message_id,
            "role": self.role,
            "content": self.content,
            "partial": self.partial,
            "complete": self.complete,
            "sources": self.sources or [],
            "analytics_data": self.analytics_data or {}
        }


@dataclass
class AnalysisProgress:
    """Analysis progress update"""
    analysis_id: str
    analysis_type: str
    stage: str
    progress: float  # 0.0 to 1.0
    status: str
    current_task: str
    estimated_completion: Optional[datetime] = None
    
    def to_event_data(self) -> Dict[str, Any]:
        """Convert to event data format"""
        return {
            "analysis_id": self.analysis_id,
            "analysis_type": self.analysis_type,
            "stage": self.stage,
            "progress": self.progress,
            "status": self.status,
            "current_task": self.current_task,
            "estimated_completion": self.estimated_completion.isoformat() if self.estimated_completion else None
        }


class WebSocketConnection:
    """Individual WebSocket connection manager"""
    
    def __init__(self, websocket, user_id: str, session_id: str):
        self.websocket = websocket
        self.user_id = user_id
        self.session_id = session_id
        self.connection_id = str(uuid.uuid4())
        self.connected_at = datetime.now()
        self.last_heartbeat = datetime.now()
        self.subscribed_events: Set[StreamEventType] = set()
        self.is_active = True
    
    async def send_event(self, event: StreamEvent) -> bool:
        """Send event to this connection"""
        try:
            if not self.is_active:
                return False
            
            # Check if connection is subscribed to this event type
            if event.event_type not in self.subscribed_events and event.event_type != StreamEventType.HEARTBEAT:
                return True  # Skip but don't fail
            
            message = json.dumps(event.to_dict())
            await self.websocket.send(message)
            return True
            
        except (ConnectionClosed, WebSocketException) as e:
            logger.warning(f"Connection {self.connection_id} closed: {e}")
            self.is_active = False
            return False
        except Exception as e:
            logger.error(f"Failed to send event to connection {self.connection_id}: {e}")
            return False
    
    async def handle_message(self, message: str) -> Optional[Dict[str, Any]]:
        """Handle incoming message from client"""
        try:
            data = json.loads(message)
            message_type = data.get("type")
            
            if message_type == "subscribe":
                event_types = data.get("events", [])
                for event_type in event_types:
                    if event_type in StreamEventType:
                        self.subscribed_events.add(StreamEventType(event_type))
                
                return {"type": "subscription_confirmed", "events": list(self.subscribed_events)}
            
            elif message_type == "unsubscribe":
                event_types = data.get("events", [])
                for event_type in event_types:
                    if event_type in StreamEventType:
                        self.subscribed_events.discard(StreamEventType(event_type))
                
                return {"type": "unsubscription_confirmed", "events": list(self.subscribed_events)}
            
            elif message_type == "heartbeat":
                self.last_heartbeat = datetime.now()
                return {"type": "heartbeat_ack", "timestamp": datetime.now().isoformat()}
            
            elif message_type == "conversation":
                # Handle conversation message from user
                return {
                    "type": "conversation_received",
                    "content": data.get("content"),
                    "session_id": self.session_id,
                    "user_id": self.user_id
                }
            
            else:
                logger.warning(f"Unknown message type: {message_type}")
                return None
                
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON from connection {self.connection_id}: {e}")
            return None
        except Exception as e:
            logger.error(f"Error handling message from connection {self.connection_id}: {e}")
            return None
    
    def close(self):
        """Close the connection"""
        self.is_active = False


class StreamingManager:
    """Manager for all streaming connections and events"""
    
    def __init__(self):
        self.connections: Dict[str, WebSocketConnection] = {}
        self.session_connections: Dict[str, List[str]] = {}  # session_id -> [connection_ids]
        self.user_connections: Dict[str, List[str]] = {}     # user_id -> [connection_ids]
        self.event_handlers: Dict[StreamEventType, List[Callable]] = {}
        self.is_running = False
        
        logger.info("StreamingManager initialized")
    
    def register_event_handler(self, event_type: StreamEventType, handler: Callable):
        """Register an event handler"""
        if event_type not in self.event_handlers:
            self.event_handlers[event_type] = []
        self.event_handlers[event_type].append(handler)
    
    async def add_connection(self, websocket, user_id: str, session_id: str) -> str:
        """Add a new WebSocket connection"""
        connection = WebSocketConnection(websocket, user_id, session_id)
        
        self.connections[connection.connection_id] = connection
        
        # Track by session
        if session_id not in self.session_connections:
            self.session_connections[session_id] = []
        self.session_connections[session_id].append(connection.connection_id)
        
        # Track by user
        if user_id not in self.user_connections:
            self.user_connections[user_id] = []
        self.user_connections[user_id].append(connection.connection_id)
        
        logger.info(f"Added WebSocket connection {connection.connection_id} for user {user_id}, session {session_id}")
        
        # Send connection status
        await self.send_event_to_connection(
            connection.connection_id,
            StreamEvent(
                event_id=str(uuid.uuid4()),
                event_type=StreamEventType.CONNECTION_STATUS,
                timestamp=datetime.now(),
                session_id=session_id,
                user_id=user_id,
                data={"status": "connected", "connection_id": connection.connection_id}
            )
        )
        
        return connection.connection_id
    
    async def remove_connection(self, connection_id: str):
        """Remove a WebSocket connection"""
        if connection_id in self.connections:
            connection = self.connections[connection_id]
            connection.close()
            
            # Remove from tracking
            self.connections.pop(connection_id, None)
            
            # Remove from session tracking
            if connection.session_id in self.session_connections:
                self.session_connections[connection.session_id] = [
                    cid for cid in self.session_connections[connection.session_id] 
                    if cid != connection_id
                ]
                if not self.session_connections[connection.session_id]:
                    del self.session_connections[connection.session_id]
            
            # Remove from user tracking
            if connection.user_id in self.user_connections:
                self.user_connections[connection.user_id] = [
                    cid for cid in self.user_connections[connection.user_id] 
                    if cid != connection_id
                ]
                if not self.user_connections[connection.user_id]:
                    del self.user_connections[connection.user_id]
            
            logger.info(f"Removed WebSocket connection {connection_id}")
    
    async def send_event_to_connection(self, connection_id: str, event: StreamEvent) -> bool:
        """Send event to a specific connection"""
        if connection_id in self.connections:
            return await self.connections[connection_id].send_event(event)
        return False
    
    async def send_event_to_session(self, session_id: str, event: StreamEvent):
        """Send event to all connections in a session"""
        if session_id in self.session_connections:
            connection_ids = self.session_connections[session_id].copy()
            for connection_id in connection_ids:
                success = await self.send_event_to_connection(connection_id, event)
                if not success:
                    await self.remove_connection(connection_id)
    
    async def send_event_to_user(self, user_id: str, event: StreamEvent):
        """Send event to all connections for a user"""
        if user_id in self.user_connections:
            connection_ids = self.user_connections[user_id].copy()
            for connection_id in connection_ids:
                success = await self.send_event_to_connection(connection_id, event)
                if not success:
                    await self.remove_connection(connection_id)
    
    async def broadcast_event(self, event: StreamEvent):
        """Broadcast event to all active connections"""
        connection_ids = list(self.connections.keys())
        for connection_id in connection_ids:
            success = await self.send_event_to_connection(connection_id, event)
            if not success:
                await self.remove_connection(connection_id)
    
    async def stream_conversation_message(
        self, 
        session_id: str, 
        user_id: str, 
        message: ConversationMessage
    ):
        """Stream a conversation message"""
        event = StreamEvent(
            event_id=str(uuid.uuid4()),
            event_type=StreamEventType.CONVERSATION_MESSAGE,
            timestamp=datetime.now(),
            session_id=session_id,
            user_id=user_id,
            data=message.to_event_data()
        )
        
        await self.send_event_to_session(session_id, event)
        
        # Trigger event handlers
        if StreamEventType.CONVERSATION_MESSAGE in self.event_handlers:
            for handler in self.event_handlers[StreamEventType.CONVERSATION_MESSAGE]:
                try:
                    await handler(event)
                except Exception as e:
                    logger.error(f"Event handler failed: {e}")
    
    async def stream_analysis_progress(
        self, 
        session_id: str, 
        user_id: str, 
        progress: AnalysisProgress
    ):
        """Stream analysis progress update"""
        event = StreamEvent(
            event_id=str(uuid.uuid4()),
            event_type=StreamEventType.ANALYSIS_UPDATE,
            timestamp=datetime.now(),
            session_id=session_id,
            user_id=user_id,
            data=progress.to_event_data()
        )
        
        await self.send_event_to_session(session_id, event)
        
        # Trigger event handlers
        if StreamEventType.ANALYSIS_UPDATE in self.event_handlers:
            for handler in self.event_handlers[StreamEventType.ANALYSIS_UPDATE]:
                try:
                    await handler(event)
                except Exception as e:
                    logger.error(f"Event handler failed: {e}")
    
    async def stream_data_refresh(self, session_id: str, user_id: str, refresh_data: Dict[str, Any]):
        """Stream data refresh notification"""
        event = StreamEvent(
            event_id=str(uuid.uuid4()),
            event_type=StreamEventType.DATA_REFRESH,
            timestamp=datetime.now(),
            session_id=session_id,
            user_id=user_id,
            data=refresh_data
        )
        
        await self.send_event_to_session(session_id, event)
    
    async def stream_agent_thinking(
        self, 
        session_id: str, 
        user_id: str, 
        thinking_data: Dict[str, Any]
    ):
        """Stream agent thinking process"""
        event = StreamEvent(
            event_id=str(uuid.uuid4()),
            event_type=StreamEventType.AGENT_THINKING,
            timestamp=datetime.now(),
            session_id=session_id,
            user_id=user_id,
            data=thinking_data
        )
        
        await self.send_event_to_session(session_id, event)
    
    async def handle_connection(self, websocket, path):
        """Handle a new WebSocket connection"""
        # Extract user_id and session_id from path or query params
        # For now, using default values - in production, extract from authentication
        user_id = "default_user"  # Should be extracted from auth
        session_id = "default_session"  # Should be extracted from query params
        
        connection_id = await self.add_connection(websocket, user_id, session_id)
        
        try:
            async for message in websocket:
                if connection_id in self.connections:
                    response = await self.connections[connection_id].handle_message(message)
                    if response:
                        await websocket.send(json.dumps(response))
                        
        except ConnectionClosed:
            logger.info(f"WebSocket connection {connection_id} closed by client")
        except Exception as e:
            logger.error(f"Error handling WebSocket connection {connection_id}: {e}")
        finally:
            await self.remove_connection(connection_id)
    
    async def start_heartbeat_task(self):
        """Start heartbeat task to keep connections alive"""
        while self.is_running:
            try:
                # Send heartbeat to all connections
                heartbeat_event = StreamEvent(
                    event_id=str(uuid.uuid4()),
                    event_type=StreamEventType.HEARTBEAT,
                    timestamp=datetime.now(),
                    session_id="",
                    user_id="",
                    data={"timestamp": datetime.now().isoformat()}
                )
                
                await self.broadcast_event(heartbeat_event)
                
                # Clean up stale connections
                await self._cleanup_stale_connections()
                
                await asyncio.sleep(30)  # Heartbeat every 30 seconds
                
            except Exception as e:
                logger.error(f"Heartbeat task error: {e}")
                await asyncio.sleep(30)
    
    async def _cleanup_stale_connections(self):
        """Clean up stale connections"""
        stale_threshold = datetime.now() - asyncio.get_event_loop().time() * 300  # 5 minutes
        
        stale_connections = []
        for connection_id, connection in self.connections.items():
            if connection.last_heartbeat < stale_threshold:
                stale_connections.append(connection_id)
        
        for connection_id in stale_connections:
            await self.remove_connection(connection_id)
    
    def start(self, host: str = "localhost", port: int = 8765):
        """Start the streaming server"""
        self.is_running = True
        
        # Start WebSocket server
        start_server = websockets.serve(self.handle_connection, host, port)
        
        # Start heartbeat task
        heartbeat_task = asyncio.create_task(self.start_heartbeat_task())
        
        logger.info(f"Streaming server started on ws://{host}:{port}")
        
        return start_server, heartbeat_task
    
    def stop(self):
        """Stop the streaming server"""
        self.is_running = False
        
        # Close all connections
        for connection in self.connections.values():
            connection.close()
        
        self.connections.clear()
        self.session_connections.clear()
        self.user_connections.clear()
        
        logger.info("Streaming server stopped")


# Global streaming manager instance
streaming_manager = StreamingManager()


# Convenience functions for easy integration
async def stream_message(session_id: str, user_id: str, role: StreamingRole, content: str, 
                         partial: bool = False, complete: bool = True,
                         sources: List[Dict[str, Any]] = None,
                         analytics_data: Dict[str, Any] = None):
    """Stream a conversation message"""
    message = ConversationMessage(
        message_id=str(uuid.uuid4()),
        role=role,
        content=content,
        partial=partial,
        complete=complete,
        sources=sources,
        analytics_data=analytics_data
    )
    
    await streaming_manager.stream_conversation_message(session_id, user_id, message)


async def stream_analysis_update(session_id: str, user_id: str, analysis_id: str,
                                analysis_type: str, stage: str, progress: float,
                                status: str, current_task: str):
    """Stream an analysis progress update"""
    progress_update = AnalysisProgress(
        analysis_id=analysis_id,
        analysis_type=analysis_type,
        stage=stage,
        progress=progress,
        status=status,
        current_task=current_task
    )
    
    await streaming_manager.stream_analysis_progress(session_id, user_id, progress_update)


async def stream_thinking_process(session_id: str, user_id: str, agent_name: str, 
                                 thinking_step: str, details: Dict[str, Any] = None):
    """Stream agent thinking process"""
    thinking_data = {
        "agent": agent_name,
        "step": thinking_step,
        "details": details or {},
        "timestamp": datetime.now().isoformat()
    }
    
    await streaming_manager.stream_agent_thinking(session_id, user_id, thinking_data)


# Server startup function
async def start_streaming_server(host: str = "localhost", port: int = 8765):
    """Start the streaming server"""
    start_server, heartbeat_task = streaming_manager.start(host, port)
    
    # Run both server and heartbeat
    await asyncio.gather(start_server, heartbeat_task)


if __name__ == "__main__":
    # Example usage
    asyncio.run(start_streaming_server())
