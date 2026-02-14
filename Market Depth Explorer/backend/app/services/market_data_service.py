import asyncio
import logging
from typing import Dict, List, Optional
from datetime import datetime
import httpx
from app.core.config import settings
from app.schemas.market_data import OrderBookData, PriceLevel
from app.services.exchange_connectors import binance_connector

logger = logging.getLogger(__name__)

class MarketDataService:
    def __init__(self):
        self.active_connections: Dict[str, Dict] = {}
        self.order_books: Dict[str, OrderBookData] = {}
        self.subscribers: Dict[str, List] = {}
        self.is_running = False
        
        # Set up Binance connector callback
        binance_connector.add_callback(self._on_orderbook_update)
    
    async def start_service(self, symbols: List[str]) -> bool:
        """Start the market data service with real exchange connections"""
        try:
            self.is_running = True
            
            # Start Binance connector
            success = await binance_connector.start(symbols)
            
            if success:
                logger.info("Market data service started successfully")
                return True
            else:
                logger.error("Failed to start market data service")
                return False
                
        except Exception as e:
            logger.error(f"Error starting market data service: {e}")
            return False
    
    async def stop_service(self):
        """Stop the market data service"""
        await binance_connector.stop()
        self.is_running = False
        logger.info("Market data service stopped")
    
    async def _on_orderbook_update(self, symbol: str, orderbook: OrderBookData):
        """Handle real-time order book updates"""
        try:
            # Update local cache
            self.order_books[symbol] = orderbook
            
            # Notify subscribers
            if symbol in self.subscribers:
                for subscriber in self.subscribers[symbol]:
                    try:
                        await subscriber(symbol, orderbook)
                    except Exception as e:
                        logger.error(f"Error notifying subscriber: {e}")
                        
        except Exception as e:
            logger.error(f"Error handling order book update: {e}")
    
    async def subscribe_symbol(self, symbol: str, subscriber):
        """Subscribe to order book updates for a symbol"""
        if symbol not in self.subscribers:
            self.subscribers[symbol] = []
        
        self.subscribers[symbol].append(subscriber)
        logger.info(f"Subscriber added for {symbol}")
        
        # Send current order book if available
        current_orderbook = self.get_orderbook(symbol)
        if current_orderbook:
            await subscriber(symbol, current_orderbook)
    
    async def unsubscribe_symbol(self, symbol: str, subscriber):
        """Unsubscribe from order book updates"""
        if symbol in self.subscribers and subscriber in self.subscribers[symbol]:
            self.subscribers[symbol].remove(subscriber)
            logger.info(f"Subscriber removed for {symbol}")
    
    def get_orderbook(self, symbol: str) -> Optional[OrderBookData]:
        """Get current order book for a symbol"""
        # Try to get from Binance connector first
        orderbook = binance_connector.get_orderbook(symbol)
        if orderbook:
            return orderbook
        
        # Fallback to local cache
        return self.order_books.get(symbol)
    
    async def get_historical_data(self, symbol: str, exchange: str, limit: int = 100):
        """Fetch historical order book data"""
        # This would integrate with various APIs for historical data
        # For now, return empty list
        return []
    
    async def get_available_symbols(self, exchange: str = "binance") -> List[str]:
        """Get list of available symbols from exchange"""
        try:
            if exchange == "binance":
                # Get symbols from Binance API
                async with httpx.AsyncClient() as client:
                    response = await client.get("https://api.binance.com/api/v3/exchangeInfo")
                    response.raise_for_status()
                    
                    data = response.json()
                    symbols = [
                        symbol['symbol'] 
                        for symbol in data['symbols'] 
                        if symbol['status'] == 'TRADING' and 'USDT' in symbol['symbol']
                    ]
                    
                    # Return top 20 most popular symbols
                    return symbols[:20]
            
            # Fallback to default symbols
            return ["BTCUSDT", "ETHUSDT", "ADAUSDT", "SOLUSDT", "DOTUSDT"]
            
        except Exception as e:
            logger.error(f"Error fetching symbols: {e}")
            return ["BTCUSDT", "ETHUSDT", "ADAUSDT", "SOLUSDT", "DOTUSDT"]
    
    async def validate_symbol(self, symbol: str, exchange: str = "binance") -> bool:
        """Validate if symbol is available on exchange"""
        try:
            if exchange == "binance":
                async with httpx.AsyncClient() as client:
                    response = await client.get(
                        f"https://api.binance.com/api/v3/ticker/24hr?symbol={symbol}"
                    )
                    return response.status_code == 200
            
            return False
            
        except Exception as e:
            logger.error(f"Error validating symbol {symbol}: {e}")
            return False

# Singleton instance
market_data_service = MarketDataService()
