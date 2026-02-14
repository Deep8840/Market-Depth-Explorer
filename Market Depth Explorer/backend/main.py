from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import market_data, websocket
from app.core.config import settings
from app.services.market_data_service import market_data_service
import uvicorn
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Market Depth Explorer API",
    description="Real-time market depth analysis and visualization platform",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(market_data.router, prefix="/api/v1", tags=["market-data"])
app.include_router(websocket.router, prefix="/ws", tags=["websocket"])

@app.get("/")
async def root():
    return {"message": "Market Depth Explorer API"}

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    try:
        # Start market data service with default symbols
        symbols = ["BTCUSDT", "ETHUSDT", "ADAUSDT"]
        success = await market_data_service.start_service(symbols)
        
        if success:
            logger.info("Market data service started successfully")
        else:
            logger.warning("Market data service failed to start, using fallback mode")
            
    except Exception as e:
        logger.error(f"Error during startup: {e}")

@app.on_event("shutdown")
async def shutdown_event():
    """Clean up on shutdown"""
    try:
        await market_data_service.stop_service()
        logger.info("Market data service stopped")
    except Exception as e:
        logger.error(f"Error during shutdown: {e}")

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
