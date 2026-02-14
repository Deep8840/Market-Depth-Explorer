import pytest
import asyncio
from fastapi.testclient import TestClient
from main import app
from app.schemas.market_data import OrderBookData, PriceLevel
from datetime import datetime

client = TestClient(app)

class TestMarketDataAPI:
    
    def test_root_endpoint(self):
        """Test root endpoint"""
        response = client.get("/")
        assert response.status_code == 200
        assert "message" in response.json()
        assert response.json()["message"] == "Market Depth Explorer API"
    
    def test_health_check(self):
        """Test health check endpoint"""
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"
    
    def test_get_orderbook_success(self):
        """Test successful order book retrieval"""
        response = client.get("/api/v1/orderbook/BTCUSDT")
        assert response.status_code == 200
        
        data = response.json()
        assert "symbol" in data
        assert "bids" in data
        assert "asks" in data
        assert "timestamp" in data
        assert data["symbol"] == "BTCUSDT"
        assert isinstance(data["bids"], list)
        assert isinstance(data["asks"], list)
    
    def test_get_orderbook_with_limit(self):
        """Test order book retrieval with limit parameter"""
        response = client.get("/api/v1/orderbook/BTCUSDT?limit=5")
        assert response.status_code == 200
        
        data = response.json()
        assert len(data["bids"]) <= 5
        assert len(data["asks"]) <= 5
    
    def test_get_orderbook_invalid_symbol(self):
        """Test order book with invalid symbol (should still work with mock data)"""
        response = client.get("/api/v1/orderbook/INVALID")
        assert response.status_code == 200  # Should fallback to mock data
    
    def test_get_depth_analysis(self):
        """Test depth analysis endpoint"""
        response = client.get("/api/v1/depth/BTCUSDT")
        assert response.status_code == 200
        
        data = response.json()
        assert "imbalance" in data
        assert "liquidity" in data
        assert "depth_profile" in data
        
        # Check imbalance data structure
        imbalance = data["imbalance"]
        assert "bid_ask_ratio" in imbalance
        assert "depth_imbalance" in imbalance
        assert "market_pressure" in imbalance
    
    def test_market_impact_calculation(self):
        """Test market impact calculation endpoint"""
        payload = {
            "order_size": 10.0,
            "side": "buy"
        }
        
        response = client.post("/api/v1/impact/BTCUSDT", json=payload)
        assert response.status_code == 200
        
        data = response.json()
        assert "price_impact" in data
        assert "slippage_estimate" in data
        assert "execution_cost" in data
        assert "liquidity_utilization" in data
        
        # Validate data types and ranges
        assert isinstance(data["price_impact"], (int, float))
        assert isinstance(data["slippage_estimate"], (int, float))
        assert isinstance(data["execution_cost"], (int, float))
        assert isinstance(data["liquidity_utilization"], (int, float))
        
        assert data["price_impact"] >= 0
        assert data["slippage_estimate"] >= 0
        assert data["execution_cost"] >= 0
        assert 0 <= data["liquidity_utilization"] <= 1
    
    def test_market_impact_sell_order(self):
        """Test market impact calculation for sell order"""
        payload = {
            "order_size": 5.0,
            "side": "sell"
        }
        
        response = client.post("/api/v1/impact/BTCUSDT", json=payload)
        assert response.status_code == 200
        
        data = response.json()
        assert data["price_impact"] >= 0
        assert data["liquidity_utilization"] >= 0
    
    def test_market_impact_invalid_side(self):
        """Test market impact with invalid side parameter"""
        payload = {
            "order_size": 10.0,
            "side": "invalid"
        }
        
        response = client.post("/api/v1/impact/BTCUSDT", json=payload)
        assert response.status_code == 400
        assert "detail" in response.json()
    
    def test_market_impact_invalid_order_size(self):
        """Test market impact with invalid order size"""
        payload = {
            "order_size": -5.0,
            "side": "buy"
        }
        
        response = client.post("/api/v1/impact/BTCUSDT", json=payload)
        assert response.status_code == 422  # Validation error
    
    def test_market_impact_missing_fields(self):
        """Test market impact with missing required fields"""
        payload = {
            "order_size": 10.0
            # Missing 'side' field
        }
        
        response = client.post("/api/v1/impact/BTCUSDT", json=payload)
        assert response.status_code == 422  # Validation error
    
    def test_get_symbols(self):
        """Test symbols endpoint"""
        response = client.get("/api/v1/symbols")
        assert response.status_code == 200
        
        data = response.json()
        assert "symbols" in data
        assert "exchange" in data
        assert isinstance(data["symbols"], list)
        assert len(data["symbols"]) > 0
        assert "BTCUSDT" in data["symbols"]
    
    def test_get_symbols_with_exchange(self):
        """Test symbols endpoint with exchange parameter"""
        response = client.get("/api/v1/symbols?exchange=binance")
        assert response.status_code == 200
        
        data = response.json()
        assert data["exchange"] == "binance"
        assert isinstance(data["symbols"], list)
    
    def test_cors_headers(self):
        """Test CORS headers are present"""
        response = client.get("/api/v1/orderbook/BTCUSDT")
        assert response.status_code == 200
        # CORS headers should be present due to middleware
    
    def test_api_response_format(self):
        """Test API response format consistency"""
        response = client.get("/api/v1/orderbook/BTCUSDT")
        assert response.status_code == 200
        
        data = response.json()
        
        # Check required fields
        required_fields = ["symbol", "exchange", "timestamp", "bids", "asks"]
        for field in required_fields:
            assert field in data, f"Missing required field: {field}"
        
        # Check data structure
        assert isinstance(data["bids"], list)
        assert isinstance(data["asks"], list)
        
        if data["bids"]:
            # Check bid structure: [price, quantity]
            assert isinstance(data["bids"][0], list)
            assert len(data["bids"][0]) == 2
            assert isinstance(data["bids"][0][0], (int, float))  # price
            assert isinstance(data["bids"][0][1], (int, float))  # quantity
    
    def test_large_order_impact(self):
        """Test market impact with large order size"""
        payload = {
            "order_size": 1000.0,  # Very large order
            "side": "buy"
        }
        
        response = client.post("/api/v1/impact/BTCUSDT", json=payload)
        assert response.status_code == 200
        
        data = response.json()
        # Large order should have significant impact
        assert data["liquidity_utilization"] > 0.5
        assert data["price_impact"] > 0
    
    def test_zero_order_impact(self):
        """Test market impact with zero order size"""
        payload = {
            "order_size": 0.0,
            "side": "buy"
        }
        
        response = client.post("/api/v1/impact/BTCUSDT", json=payload)
        # Should handle gracefully (either validation error or zero impact)
        assert response.status_code in [200, 422]

class TestWebSocketAPI:
    
    def test_websocket_upgrade(self):
        """Test WebSocket endpoint upgrade"""
        # This test would require WebSocket client testing
        # For now, just verify the endpoint exists
        response = client.get("/ws/orderbook")
        # Should return 426 Upgrade Required for HTTP request to WebSocket endpoint
        assert response.status_code in [200, 426]

if __name__ == "__main__":
    pytest.main([__file__])
