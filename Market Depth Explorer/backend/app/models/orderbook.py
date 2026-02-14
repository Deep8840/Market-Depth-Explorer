from sqlalchemy import Column, Integer, String, Float, DateTime, JSON, Boolean
from sqlalchemy.sql import func
from app.core.database import Base

class OrderBook(Base):
    __tablename__ = "order_books"
    
    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String, index=True, nullable=False)
    exchange = Column(String, nullable=False)
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    
    # Order book data as JSON
    bids = Column(JSON, nullable=False)  # List of [price, quantity] pairs
    asks = Column(JSON, nullable=False)  # List of [price, quantity] pairs
    
    # Calculated metrics
    best_bid = Column(Float)
    best_ask = Column(Float)
    spread = Column(Float)
    total_bid_volume = Column(Float)
    total_ask_volume = Column(Float)
    
    # Depth imbalance metrics
    bid_ask_ratio = Column(Float)
    depth_imbalance = Column(Float)
    
    is_active = Column(Boolean, default=True)

class MarketDepth(Base):
    __tablename__ = "market_depth"
    
    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String, index=True, nullable=False)
    exchange = Column(String, nullable=False)
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    
    # Depth levels
    price_level = Column(Float, nullable=False)
    bid_volume = Column(Float, default=0.0)
    ask_volume = Column(Float, default=0.0)
    
    # Cumulative data
    cumulative_bid_volume = Column(Float, default=0.0)
    cumulative_ask_volume = Column(Float, default=0.0)
    
    # Liquidity metrics
    liquidity_score = Column(Float)
    price_impact = Column(Float)
