from fastapi import APIRouter, Depends, HTTPException, Query, Body
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
import logging
from app.core.database import get_db
from app.models.orderbook import OrderBook
from app.services.depth_analytics import DepthAnalyticsService
from app.services.market_data_service import market_data_service
from app.schemas.market_data import OrderBookData, DepthImbalance, MarketImpact, LiquidityDistribution

class MarketImpactRequest(BaseModel):
    order_size: float
    side: str

router = APIRouter()

logger = logging.getLogger(__name__)

@router.get("/orderbook/{symbol}")
async def get_orderbook(
    symbol: str,
    exchange: str = "binance",
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """Get current order book for a symbol"""
    try:
        # Get real order book from market data service
        orderbook = market_data_service.get_orderbook(symbol)
        
        if orderbook:
            # Convert to response format
            return {
                "symbol": orderbook.symbol,
                "exchange": orderbook.exchange,
                "timestamp": orderbook.timestamp.isoformat(),
                "bids": [[bid.price, bid.quantity] for bid in orderbook.bids[:limit]],
                "asks": [[ask.price, ask.quantity] for ask in orderbook.asks[:limit]],
                "best_bid": orderbook.best_bid,
                "best_ask": orderbook.best_ask,
                "spread": orderbook.spread,
                "total_bid_volume": orderbook.total_bid_volume,
                "total_ask_volume": orderbook.total_ask_volume
            }
        else:
            # Fallback to mock data if real data not available
            logger.warning(f"No real data available for {symbol}, using mock data")
            return {
                "symbol": symbol,
                "exchange": exchange,
                "timestamp": "2024-01-01T00:00:00Z",
                "bids": [[100.0, 10.0], [99.5, 5.0], [99.0, 8.0]],
                "asks": [[100.5, 7.0], [101.0, 12.0], [101.5, 6.0]]
            }
            
    except Exception as e:
        logger.error(f"Error fetching order book for {symbol}: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch order book")

@router.get("/depth/{symbol}")
async def get_depth_analysis(
    symbol: str,
    exchange: str = "binance",
    db: Session = Depends(get_db)
):
    """Get depth analysis for a symbol"""
    # Mock orderbook data for demonstration
    from app.schemas.market_data import PriceLevel, OrderBookData
    from datetime import datetime
    
    mock_orderbook = OrderBookData(
        symbol=symbol,
        exchange=exchange,
        timestamp=datetime.utcnow(),
        bids=[
            PriceLevel(price=100.0, quantity=10.0),
            PriceLevel(price=99.5, quantity=5.0),
            PriceLevel(price=99.0, quantity=8.0)
        ],
        asks=[
            PriceLevel(price=100.5, quantity=7.0),
            PriceLevel(price=101.0, quantity=12.0),
            PriceLevel(price=101.5, quantity=6.0)
        ]
    )
    
    # Calculate analytics
    imbalance = DepthAnalyticsService.calculate_depth_imbalance(mock_orderbook)
    liquidity = DepthAnalyticsService.analyze_liquidity_distribution(mock_orderbook)
    depth_profile = DepthAnalyticsService.calculate_depth_profile(mock_orderbook)
    
    return {
        "imbalance": imbalance,
        "liquidity": liquidity,
        "depth_profile": depth_profile
    }

@router.post("/impact/{symbol}")
async def calculate_market_impact(
    symbol: str,
    request: MarketImpactRequest,
    exchange: str = "binance",
    db: Session = Depends(get_db)
):
    """Calculate market impact for an order"""
    if request.side not in ["buy", "sell"]:
        raise HTTPException(status_code=400, detail="Side must be 'buy' or 'sell'")
    
    # Mock orderbook data
    from app.schemas.market_data import PriceLevel, OrderBookData
    from datetime import datetime
    
    mock_orderbook = OrderBookData(
        symbol=symbol,
        exchange=exchange,
        timestamp=datetime.utcnow(),
        bids=[
            PriceLevel(price=100.0, quantity=10.0),
            PriceLevel(price=99.5, quantity=5.0),
            PriceLevel(price=99.0, quantity=8.0)
        ],
        asks=[
            PriceLevel(price=100.5, quantity=7.0),
            PriceLevel(price=101.0, quantity=12.0),
            PriceLevel(price=101.5, quantity=6.0)
        ]
    )
    
    impact = DepthAnalyticsService.calculate_market_impact(mock_orderbook, request.order_size, request.side)
    return impact

@router.get("/symbols")
async def get_available_symbols(exchange: str = "binance"):
    """Get list of available symbols"""
    try:
        symbols = await market_data_service.get_available_symbols(exchange)
        return {
            "symbols": symbols,
            "exchange": exchange
        }
    except Exception as e:
        logger.error(f"Error fetching symbols: {e}")
        # Fallback to default symbols
        return {
            "symbols": ["BTCUSDT", "ETHUSDT", "ADAUSDT", "SOLUSDT", "DOTUSDT"],
            "exchange": exchange
        }
