import asyncio
import json
import logging
import websockets
from typing import Dict, List, Optional, Callable
from datetime import datetime
from app.schemas.market_data import OrderBookData, PriceLevel
from app.core.config import settings

logger = logging.getLogger(__name__)

class BinanceConnector:
    """Real-time Binance WebSocket connector for order book data"""
    
    def __init__(self):
        self.ws_url = "wss://stream.binance.com:9443/ws"
        self.rest_url = "https://api.binance.com/api/v3"
        self.connections: Dict[str, websockets.WebSocketServerProtocol] = {}
        self.order_books: Dict[str, OrderBookData] = {}
        self.callbacks: List[Callable] = []
        self.is_running = False
        
    async def connect_symbol(self, symbol: str) -> bool:
        """Connect to Binance WebSocket for a specific symbol"""
        try:
            # Convert symbol to Binance format (BTCUSDT -> btcusdt)
            binance_symbol = symbol.lower()
            ws_url = f"{self.ws_url}/{binance_symbol}@depth20@100ms"
            
            logger.info(f"Connecting to Binance for {symbol}")
            websocket = await websockets.connect(ws_url)
            self.connections[symbol] = websocket
            
            # Start processing messages for this symbol
            asyncio.create_task(self._process_messages(symbol, websocket))
            
            # Get initial order book snapshot
            await self._get_initial_orderbook(symbol)
            
            logger.info(f"Successfully connected to Binance for {symbol}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to connect to Binance for {symbol}: {e}")
            return False
    
    async def disconnect_symbol(self, symbol: str):
        """Disconnect WebSocket connection for a symbol"""
        if symbol in self.connections:
            await self.connections[symbol].close()
            del self.connections[symbol]
            logger.info(f"Disconnected from Binance for {symbol}")
    
    async def disconnect_all(self):
        """Disconnect all WebSocket connections"""
        for symbol in list(self.connections.keys()):
            await self.disconnect_symbol(symbol)
        self.is_running = False
    
    async def _process_messages(self, symbol: str, websocket):
        """Process incoming WebSocket messages"""
        try:
            while True:
                message = await websocket.recv()
                data = json.loads(message)
                
                if data.get('e') == 'depthUpdate':
                    orderbook = self._parse_depth_update(data, symbol)
                    self.order_books[symbol] = orderbook
                    
                    # Notify callbacks
                    for callback in self.callbacks:
                        try:
                            await callback(symbol, orderbook)
                        except Exception as e:
                            logger.error(f"Error in callback: {e}")
                            
        except websockets.exceptions.ConnectionClosed:
            logger.warning(f"WebSocket connection closed for {symbol}")
            if symbol in self.connections:
                del self.connections[symbol]
        except Exception as e:
            logger.error(f"Error processing messages for {symbol}: {e}")
    
    async def _get_initial_orderbook(self, symbol: str):
        """Get initial order book snapshot from REST API"""
        try:
            import httpx
            
            params = {
                'symbol': symbol,
                'limit': 100
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.get(f"{self.rest_url}/depth", params=params)
                response.raise_for_status()
                
                data = response.json()
                orderbook = self._parse_rest_orderbook(data, symbol)
                self.order_books[symbol] = orderbook
                
                logger.info(f"Got initial order book for {symbol}")
                
        except Exception as e:
            logger.error(f"Failed to get initial order book for {symbol}: {e}")
    
    def _parse_depth_update(self, data: dict, symbol: str) -> OrderBookData:
        """Parse Binance depth update WebSocket message"""
        try:
            # Update existing order book or create new one
            if symbol not in self.order_books:
                # Create new order book from update
                bids = [PriceLevel(price=float(bid[0]), quantity=float(bid[1])) 
                       for bid in data['bids'] if float(bid[1]) > 0]
                asks = [PriceLevel(price=float(ask[0]), quantity=float(ask[1])) 
                       for ask in data['asks'] if float(ask[1]) > 0]
            else:
                # Update existing order book
                bids = self._update_order_book_side(
                    self.order_books[symbol].bids, 
                    data['bids']
                )
                asks = self._update_order_book_side(
                    self.order_books[symbol].asks, 
                    data['asks']
                )
            
            # Sort by price
            bids.sort(key=lambda x: x.price, reverse=True)
            asks.sort(key=lambda x: x.price)
            
            # Calculate metrics
            best_bid = bids[0].price if bids else None
            best_ask = asks[0].price if asks else None
            spread = (best_ask - best_bid) if best_bid and best_ask else None
            
            total_bid_volume = sum(bid.quantity for bid in bids)
            total_ask_volume = sum(ask.quantity for ask in asks)
            
            return OrderBookData(
                symbol=symbol,
                exchange="binance",
                timestamp=datetime.utcnow(),
                bids=bids,
                asks=asks,
                best_bid=best_bid,
                best_ask=best_ask,
                spread=spread,
                total_bid_volume=total_bid_volume,
                total_ask_volume=total_ask_volume
            )
            
        except Exception as e:
            logger.error(f"Error parsing depth update: {e}")
            return self.order_books.get(symbol, OrderBookData(
                symbol=symbol,
                exchange="binance",
                timestamp=datetime.utcnow(),
                bids=[],
                asks=[]
            ))
    
    def _parse_rest_orderbook(self, data: dict, symbol: str) -> OrderBookData:
        """Parse Binance REST API order book response"""
        bids = [PriceLevel(price=float(bid[0]), quantity=float(bid[1])) 
               for bid in data['bids']]
        asks = [PriceLevel(price=float(ask[0]), quantity=float(ask[1])) 
               for ask in data['asks']]
        
        best_bid = bids[0].price if bids else None
        best_ask = asks[0].price if asks else None
        spread = (best_ask - best_bid) if best_bid and best_ask else None
        
        total_bid_volume = sum(bid.quantity for bid in bids)
        total_ask_volume = sum(ask.quantity for ask in asks)
        
        return OrderBookData(
            symbol=symbol,
            exchange="binance",
            timestamp=datetime.utcnow(),
            bids=bids,
            asks=asks,
            best_bid=best_bid,
            best_ask=best_ask,
            spread=spread,
            total_bid_volume=total_bid_volume,
            total_ask_volume=total_ask_volume
        )
    
    def _update_order_book_side(self, current_levels: List[PriceLevel], 
                               updates: List[List[float]]) -> List[PriceLevel]:
        """Update one side of the order book with new data"""
        # Create price map for fast lookup
        price_map = {level.price: level for level in current_levels}
        
        # Apply updates
        for update in updates:
            price = float(update[0])
            quantity = float(update[1])
            
            if quantity == 0:
                # Remove level if quantity is 0
                if price in price_map:
                    del price_map[price]
            else:
                # Update or add level
                price_map[price] = PriceLevel(price=price, quantity=quantity)
        
        # Convert back to list and sort
        updated_levels = list(price_map.values())
        return updated_levels
    
    def get_orderbook(self, symbol: str) -> Optional[OrderBookData]:
        """Get current order book for a symbol"""
        return self.order_books.get(symbol)
    
    def add_callback(self, callback: Callable):
        """Add callback function for order book updates"""
        self.callbacks.append(callback)
    
    def remove_callback(self, callback: Callable):
        """Remove callback function"""
        if callback in self.callbacks:
            self.callbacks.remove(callback)
    
    async def start(self, symbols: List[str]) -> bool:
        """Start connector for multiple symbols"""
        try:
            self.is_running = True
            success_count = 0
            
            for symbol in symbols:
                if await self.connect_symbol(symbol):
                    success_count += 1
                else:
                    logger.warning(f"Failed to connect {symbol}")
            
            logger.info(f"Binance connector started: {success_count}/{len(symbols)} symbols")
            return success_count > 0
            
        except Exception as e:
            logger.error(f"Failed to start Binance connector: {e}")
            return False
    
    async def stop(self):
        """Stop connector and clean up"""
        await self.disconnect_all()
        logger.info("Binance connector stopped")

# Singleton instance
binance_connector = BinanceConnector()
