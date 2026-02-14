from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime

class PriceLevel(BaseModel):
    price: float
    quantity: float
    orders_count: Optional[int] = None

class OrderBookData(BaseModel):
    symbol: str
    exchange: str
    timestamp: datetime
    bids: List[PriceLevel]
    asks: List[PriceLevel]
    best_bid: Optional[float] = None
    best_ask: Optional[float] = None
    spread: Optional[float] = None
    total_bid_volume: Optional[float] = None
    total_ask_volume: Optional[float] = None

class DepthImbalance(BaseModel):
    bid_ask_ratio: float
    depth_imbalance: float
    liquidity_score: Optional[float] = None
    market_pressure: str  # "buying", "selling", "balanced"

class MarketImpact(BaseModel):
    price_impact: float
    slippage_estimate: float
    execution_cost: float
    liquidity_utilization: float

class LiquidityDistribution(BaseModel):
    price_levels: List[PriceLevel]
    concentration_metrics: Dict[str, float]
    support_levels: List[float]
    resistance_levels: List[float]

class WebSocketMessage(BaseModel):
    type: str
    data: Dict[str, Any]
    timestamp: datetime = Field(default_factory=datetime.utcnow)
