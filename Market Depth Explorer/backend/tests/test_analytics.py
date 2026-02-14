import pytest
from datetime import datetime
from app.services.depth_analytics import DepthAnalyticsService
from app.schemas.market_data import OrderBookData, PriceLevel

class TestDepthAnalytics:
    
    def create_test_orderbook(self, bid_volume=100, ask_volume=100):
        """Helper method to create test order book"""
        bids = [
            PriceLevel(price=100.0, quantity=bid_volume * 0.5),
            PriceLevel(price=99.5, quantity=bid_volume * 0.3),
            PriceLevel(price=99.0, quantity=bid_volume * 0.2)
        ]
        
        asks = [
            PriceLevel(price=100.5, quantity=ask_volume * 0.4),
            PriceLevel(price=101.0, quantity=ask_volume * 0.4),
            PriceLevel(price=101.5, quantity=ask_volume * 0.2)
        ]
        
        return OrderBookData(
            symbol="BTCUSDT",
            exchange="binance",
            timestamp=datetime.utcnow(),
            bids=bids,
            asks=asks,
            best_bid=100.0,
            best_ask=100.5,
            spread=0.5,
            total_bid_volume=bid_volume,
            total_ask_volume=ask_volume
        )
    
    def test_calculate_depth_imbalance_balanced(self):
        """Test depth imbalance calculation with balanced order book"""
        orderbook = self.create_test_orderbook(bid_volume=100, ask_volume=100)
        result = DepthAnalyticsService.calculate_depth_imbalance(orderbook)
        
        assert result.bid_ask_ratio == 1.0
        assert result.depth_imbalance == 0.0
        assert result.market_pressure == "balanced"
        assert result.liquidity_score > 0
    
    def test_calculate_depth_imbalance_buying_pressure(self):
        """Test depth imbalance with buying pressure"""
        orderbook = self.create_test_orderbook(bid_volume=150, ask_volume=100)
        result = DepthAnalyticsService.calculate_depth_imbalance(orderbook)
        
        assert result.bid_ask_ratio == 1.5
        assert result.depth_imbalance > 0.0
        assert result.market_pressure == "buying"
        assert result.liquidity_score > 0
    
    def test_calculate_depth_imbalance_selling_pressure(self):
        """Test depth imbalance with selling pressure"""
        orderbook = self.create_test_orderbook(bid_volume=80, ask_volume=120)
        result = DepthAnalyticsService.calculate_depth_imbalance(orderbook)
        
        assert result.bid_ask_ratio == 0.67  # 80/120
        assert result.depth_imbalance > 0.0
        assert result.market_pressure == "selling"
        assert result.liquidity_score > 0
    
    def test_calculate_depth_imbalance_empty_orderbook(self):
        """Test depth imbalance with empty order book"""
        empty_orderbook = OrderBookData(
            symbol="BTCUSDT",
            exchange="binance",
            timestamp=datetime.utcnow(),
            bids=[],
            asks=[]
        )
        
        result = DepthAnalyticsService.calculate_depth_imbalance(empty_orderbook)
        
        assert result.bid_ask_ratio == 1.0
        assert result.depth_imbalance == 0.0
        assert result.market_pressure == "balanced"
    
    def test_calculate_market_impact_buy_order(self):
        """Test market impact calculation for buy order"""
        orderbook = self.create_test_orderbook()
        result = DepthAnalyticsService.calculate_market_impact(orderbook, 10.0, "buy")
        
        assert result.price_impact >= 0
        assert result.slippage_estimate >= 0
        assert result.execution_cost >= 0
        assert result.liquidity_utilization >= 0
        assert result.liquidity_utilization <= 1
    
    def test_calculate_market_impact_sell_order(self):
        """Test market impact calculation for sell order"""
        orderbook = self.create_test_orderbook()
        result = DepthAnalyticsService.calculate_market_impact(orderbook, 10.0, "sell")
        
        assert result.price_impact >= 0
        assert result.slippage_estimate >= 0
        assert result.execution_cost >= 0
        assert result.liquidity_utilization >= 0
        assert result.liquidity_utilization <= 1
    
    def test_calculate_market_impact_large_order(self):
        """Test market impact with large order"""
        orderbook = self.create_test_orderbook(bid_volume=100, ask_volume=100)
        result = DepthAnalyticsService.calculate_market_impact(orderbook, 200.0, "buy")
        
        # Large order should have higher impact
        assert result.liquidity_utilization > 0.5
        assert result.price_impact > 0
    
    def test_calculate_market_impact_small_order(self):
        """Test market impact with small order"""
        orderbook = self.create_test_orderbook(bid_volume=100, ask_volume=100)
        result = DepthAnalyticsService.calculate_market_impact(orderbook, 1.0, "buy")
        
        # Small order should have lower impact
        assert result.liquidity_utilization < 0.1
        assert result.price_impact >= 0
    
    def test_analyze_liquidity_distribution(self):
        """Test liquidity distribution analysis"""
        orderbook = self.create_test_orderbook()
        result = DepthAnalyticsService.analyze_liquidity_distribution(orderbook)
        
        assert result.price_levels is not None
        assert len(result.price_levels) > 0
        assert result.concentration_metrics is not None
        assert "hhi" in result.concentration_metrics
        assert result.support_levels is not None
        assert result.resistance_levels is not None
        assert len(result.support_levels) > 0
        assert len(result.resistance_levels) > 0
    
    def test_calculate_depth_profile(self):
        """Test depth profile calculation"""
        orderbook = self.create_test_orderbook()
        result = DepthAnalyticsService.calculate_depth_profile(orderbook, depth_levels=10)
        
        assert "bids" in result
        assert "asks" in result
        assert "total_bid_volume" in result
        assert "total_ask_volume" in result
        assert len(result["bids"]) <= 10
        assert len(result["asks"]) <= 10
        assert result["total_bid_volume"] > 0
        assert result["total_ask_volume"] > 0
    
    def test_edge_case_zero_quantities(self):
        """Test handling of zero quantities"""
        orderbook = OrderBookData(
            symbol="BTCUSDT",
            exchange="binance",
            timestamp=datetime.utcnow(),
            bids=[
                PriceLevel(price=100.0, quantity=0.0),
                PriceLevel(price=99.5, quantity=0.0)
            ],
            asks=[
                PriceLevel(price=100.5, quantity=0.0),
                PriceLevel(price=101.0, quantity=0.0)
            ]
        )
        
        # Should handle zero quantities gracefully
        result = DepthAnalyticsService.calculate_depth_imbalance(orderbook)
        assert result.bid_ask_ratio == 1.0  # Should default to balanced
        assert result.depth_imbalance == 0.0
    
    def test_invalid_side_parameter(self):
        """Test market impact with invalid side parameter"""
        orderbook = self.create_test_orderbook()
        
        # This should not raise an exception, but handle gracefully
        with pytest.raises(ValueError):
            DepthAnalyticsService.calculate_market_impact(orderbook, 10.0, "invalid")
    
    def test_single_level_orderbook(self):
        """Test with single level order book"""
        orderbook = OrderBookData(
            symbol="BTCUSDT",
            exchange="binance",
            timestamp=datetime.utcnow(),
            bids=[PriceLevel(price=100.0, quantity=50.0)],
            asks=[PriceLevel(price=100.5, quantity=50.0)]
        )
        
        # Should handle single level order book
        result = DepthAnalyticsService.calculate_depth_imbalance(orderbook)
        assert result.bid_ask_ratio == 1.0
        assert result.market_pressure == "balanced"
        
        impact = DepthAnalyticsService.calculate_market_impact(orderbook, 10.0, "buy")
        assert impact.price_impact >= 0
        assert impact.liquidity_utilization == 0.2  # 10/50

if __name__ == "__main__":
    pytest.main([__file__])
