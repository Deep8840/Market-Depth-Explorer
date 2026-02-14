from typing import List, Dict
from app.schemas.market_data import OrderBookData, DepthImbalance, MarketImpact, LiquidityDistribution, PriceLevel

class DepthAnalyticsService:
    
    @staticmethod
    def calculate_depth_imbalance(orderbook: OrderBookData) -> DepthImbalance:
        """Calculate depth imbalance metrics"""
        if not orderbook.bids or not orderbook.asks:
            return DepthImbalance(
                bid_ask_ratio=1.0,
                depth_imbalance=0.0,
                market_pressure="balanced"
            )
        
        total_bid_volume = sum(bid.quantity for bid in orderbook.bids)
        total_ask_volume = sum(ask.quantity for ask in orderbook.asks)
        
        # Bid/Ask ratio
        bid_ask_ratio = total_bid_volume / total_ask_volume if total_ask_volume > 0 else 1.0
        
        # Depth imbalance (0 = balanced, 1 = maximum imbalance)
        depth_imbalance = abs(bid_ask_ratio - 1.0) / max(bid_ask_ratio, 1.0)
        
        # Market pressure classification
        if bid_ask_ratio > 1.2:
            market_pressure = "buying"
        elif bid_ask_ratio < 0.8:
            market_pressure = "selling"
        else:
            market_pressure = "balanced"
        
        # Liquidity score (0-1, higher = more liquid)
        liquidity_score = min(total_bid_volume + total_ask_volume, 1.0)
        
        return DepthImbalance(
            bid_ask_ratio=bid_ask_ratio,
            depth_imbalance=depth_imbalance,
            liquidity_score=liquidity_score,
            market_pressure=market_pressure
        )
    
    @staticmethod
    def calculate_market_impact(orderbook: OrderBookData, order_size: float, side: str) -> MarketImpact:
        """Calculate estimated market impact for a given order size"""
        if side not in ["buy", "sell"]:
            raise ValueError("Side must be 'buy' or 'sell'")
        
        if side == "buy":
            levels = orderbook.asks
        else:
            levels = orderbook.bids
        
        if not levels:
            return MarketImpact(
                price_impact=0.0,
                slippage_estimate=0.0,
                execution_cost=0.0,
                liquidity_utilization=0.0
            )
        
        # Calculate average execution price
        remaining_size = order_size
        total_cost = 0.0
        executed_volume = 0.0
        
        for level in levels:
            if remaining_size <= 0:
                break
            
            volume_at_level = min(remaining_size, level.quantity)
            total_cost += volume_at_level * level.price
            executed_volume += volume_at_level
            remaining_size -= volume_at_level
        
        if executed_volume == 0:
            return MarketImpact(
                price_impact=0.0,
                slippage_estimate=0.0,
                execution_cost=0.0,
                liquidity_utilization=0.0
            )
        
        avg_execution_price = total_cost / executed_volume
        
        # Calculate price impact
        if side == "buy":
            reference_price = orderbook.best_ask or levels[0].price
        else:
            reference_price = orderbook.best_bid or levels[0].price
        
        price_impact = abs(avg_execution_price - reference_price) / reference_price
        
        # Slippage estimate (in basis points)
        slippage_estimate = price_impact * 10000
        
        # Execution cost
        execution_cost = abs(avg_execution_price - reference_price) * executed_volume
        
        # Liquidity utilization
        total_liquidity = sum(level.quantity for level in levels)
        liquidity_utilization = order_size / total_liquidity if total_liquidity > 0 else 0
        
        return MarketImpact(
            price_impact=price_impact,
            slippage_estimate=slippage_estimate,
            execution_cost=execution_cost,
            liquidity_utilization=liquidity_utilization
        )
    
    @staticmethod
    def analyze_liquidity_distribution(orderbook: OrderBookData) -> LiquidityDistribution:
        """Analyze liquidity distribution across price levels"""
        all_levels = orderbook.bids + orderbook.asks
        
        # Calculate concentration metrics
        volumes = [level.quantity for level in all_levels]
        total_volume = sum(volumes)
        
        # Herfindahl-Hirschman Index for concentration
        if total_volume > 0:
            market_shares = [v / total_volume for v in volumes]
            hhi = sum(share ** 2 for share in market_shares)
        else:
            hhi = 0
        
        # Identify support and resistance levels
        support_levels = [bid.price for bid in orderbook.bids[:5]]  # Top 5 bid levels
        resistance_levels = [ask.price for ask in orderbook.asks[:5]]  # Top 5 ask levels
        
        concentration_metrics = {
            "hhi": hhi,
            "total_volume": total_volume,
            "num_levels": len(all_levels),
            "avg_volume_per_level": total_volume / len(all_levels) if all_levels else 0
        }
        
        return LiquidityDistribution(
            price_levels=all_levels,
            concentration_metrics=concentration_metrics,
            support_levels=support_levels,
            resistance_levels=resistance_levels
        )
    
    @staticmethod
    def calculate_depth_profile(orderbook: OrderBookData, depth_levels: int = 10) -> Dict:
        """Calculate depth profile for visualization"""
        bid_depth = []
        ask_depth = []
        
        cumulative_bid_volume = 0
        cumulative_ask_volume = 0
        
        # Calculate cumulative volumes
        for i in range(min(depth_levels, len(orderbook.bids))):
            if i < len(orderbook.bids):
                cumulative_bid_volume += orderbook.bids[i].quantity
                bid_depth.append({
                    "price": orderbook.bids[i].price,
                    "volume": orderbook.bids[i].quantity,
                    "cumulative_volume": cumulative_bid_volume
                })
        
        for i in range(min(depth_levels, len(orderbook.asks))):
            if i < len(orderbook.asks):
                cumulative_ask_volume += orderbook.asks[i].quantity
                ask_depth.append({
                    "price": orderbook.asks[i].price,
                    "volume": orderbook.asks[i].quantity,
                    "cumulative_volume": cumulative_ask_volume
                })
        
        return {
            "bids": bid_depth,
            "asks": ask_depth,
            "total_bid_volume": cumulative_bid_volume,
            "total_ask_volume": cumulative_ask_volume
        }
