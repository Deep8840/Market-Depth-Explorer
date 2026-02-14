import json
import logging
from fastapi import WebSocket, WebSocketDisconnect
from app.websocket.connection_manager import manager
from app.services.market_data_service import market_data_service
from app.services.depth_analytics import DepthAnalyticsService

logger = logging.getLogger(__name__)

async def handle_websocket_connection(websocket: WebSocket):
    """Handle WebSocket connection lifecycle"""
    await manager.connect(websocket)
    
    try:
        while True:
            # Receive message from client
            data = await websocket.receive_text()
            message = json.loads(data)
            
            message_type = message.get("type")
            
            if message_type == "subscribe":
                symbols = message.get("symbols", [])
                await manager.subscribe(websocket, symbols)
                
                # Start data streams for new subscriptions
                for symbol in symbols:
                    await start_symbol_stream(symbol)
                
            elif message_type == "unsubscribe":
                symbols = message.get("symbols", [])
                await manager.unsubscribe(websocket, symbols)
                
            elif message_type == "get_orderbook":
                symbol = message.get("symbol")
                if symbol:
                    orderbook = market_data_service.order_books.get(symbol)
                    if orderbook:
                        await websocket.send_text(json.dumps({
                            "type": "orderbook_snapshot",
                            "symbol": symbol,
                            "data": orderbook.dict(),
                            "timestamp": orderbook.timestamp.isoformat()
                        }))
            
            elif message_type == "get_analysis":
                symbol = message.get("symbol")
                if symbol:
                    orderbook = market_data_service.order_books.get(symbol)
                    if orderbook:
                        # Calculate analytics
                        imbalance = DepthAnalyticsService.calculate_depth_imbalance(orderbook)
                        liquidity = DepthAnalyticsService.analyze_liquidity_distribution(orderbook)
                        
                        await websocket.send_text(json.dumps({
                            "type": "analysis_update",
                            "symbol": symbol,
                            "data": {
                                "imbalance": imbalance.dict(),
                                "liquidity": liquidity.dict()
                            },
                            "timestamp": orderbook.timestamp.isoformat()
                        }))
            
            else:
                logger.warning(f"Unknown message type: {message_type}")
                
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        logger.info("WebSocket client disconnected")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        manager.disconnect(websocket)

async def start_symbol_stream(symbol: str):
    """Start real-time data stream for a symbol"""
    # This would integrate with actual exchange connections
    # For now, we'll simulate with periodic updates
    pass

async def broadcast_orderbook_update(symbol: str, orderbook_data):
    """Broadcast orderbook updates to subscribed clients"""
    await manager.broadcast_to_symbol(symbol, orderbook_data)

async def start_heartbeat_task():
    """Start periodic heartbeat to keep connections alive"""
    import asyncio
    from app.core.config import settings
    
    while True:
        await asyncio.sleep(settings.WS_HEARTBEAT_INTERVAL)
        await manager.broadcast_heartbeat()
