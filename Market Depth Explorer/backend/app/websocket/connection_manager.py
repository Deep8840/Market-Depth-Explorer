from fastapi import WebSocket, WebSocketDisconnect
from typing import List, Dict
import json
import asyncio
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []
        self.subscriptions: Dict[WebSocket, List[str]] = {}
    
    async def connect(self, websocket: WebSocket):
        """Accept and store WebSocket connection"""
        await websocket.accept()
        self.active_connections.append(websocket)
        self.subscriptions[websocket] = []
        logger.info(f"New WebSocket connection. Total connections: {len(self.active_connections)}")
    
    def disconnect(self, websocket: WebSocket):
        """Remove WebSocket connection"""
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        if websocket in self.subscriptions:
            del self.subscriptions[websocket]
        logger.info(f"WebSocket disconnected. Total connections: {len(self.active_connections)}")
    
    async def subscribe(self, websocket: WebSocket, symbols: List[str]):
        """Subscribe to specific symbols"""
        if websocket in self.subscriptions:
            self.subscriptions[websocket].extend(symbols)
            self.subscriptions[websocket] = list(set(self.subscriptions[websocket]))  # Remove duplicates
            
            # Send confirmation
            await websocket.send_text(json.dumps({
                "type": "subscription_confirmation",
                "symbols": symbols,
                "timestamp": datetime.utcnow().isoformat()
            }))
    
    async def unsubscribe(self, websocket: WebSocket, symbols: List[str]):
        """Unsubscribe from specific symbols"""
        if websocket in self.subscriptions:
            for symbol in symbols:
                if symbol in self.subscriptions[websocket]:
                    self.subscriptions[websocket].remove(symbol)
            
            # Send confirmation
            await websocket.send_text(json.dumps({
                "type": "unsubscription_confirmation", 
                "symbols": symbols,
                "timestamp": datetime.utcnow().isoformat()
            }))
    
    async def broadcast_to_symbol(self, symbol: str, message: dict):
        """Broadcast message to all subscribers of a symbol"""
        message_json = json.dumps({
            "type": "orderbook_update",
            "symbol": symbol,
            "data": message,
            "timestamp": datetime.utcnow().isoformat()
        })
        
        disconnected = []
        for connection in self.active_connections:
            try:
                if connection in self.subscriptions and symbol in self.subscriptions[connection]:
                    await connection.send_text(message_json)
            except Exception as e:
                logger.error(f"Error broadcasting to connection: {e}")
                disconnected.append(connection)
        
        # Clean up disconnected connections
        for connection in disconnected:
            self.disconnect(connection)
    
    async def broadcast_heartbeat(self):
        """Send heartbeat to all connections"""
        heartbeat = {
            "type": "heartbeat",
            "timestamp": datetime.utcnow().isoformat()
        }
        
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_text(json.dumps(heartbeat))
            except Exception as e:
                logger.error(f"Error sending heartbeat: {e}")
                disconnected.append(connection)
        
        # Clean up disconnected connections
        for connection in disconnected:
            self.disconnect(connection)
    
    async def get_connection_stats(self):
        """Get connection statistics"""
        return {
            "total_connections": len(self.active_connections),
            "subscriptions": {
                str(id(conn)): symbols 
                for conn, symbols in self.subscriptions.items()
            }
        }

# Singleton instance
manager = ConnectionManager()
