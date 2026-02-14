from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from app.websocket.handlers import handle_websocket_connection, start_heartbeat_task
import asyncio

router = APIRouter()

@router.websocket("/orderbook")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time order book data"""
    await handle_websocket_connection(websocket)

# Note: startup events should be moved to main.py for better organization
