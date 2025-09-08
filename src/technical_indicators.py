"""
Technical Indicators Module for Trend-Emotion-Timing Framework
Implements 40 trend indicators and 12 emotion indicators based on Dr. Oliver Reiss's research
"""

import numpy as np
import pandas as pd
from typing import List, Tuple, Optional
import logging

logger = logging.getLogger(__name__)

class TechnicalIndicators:
    """
    Technical Indicators Calculator for Trend-Emotion-Timing Framework
    """
    
    def __init__(self):
        # Trend indicator parameters
        self.roc_periods = [24, 32, 48, 64, 96, 128, 192, 256, 384, 512]
        self.sma_periods = [24, 32, 48, 64, 96, 128, 192, 256, 384, 512]
        self.crossover_pairs = [
            (20, 50), (50, 100), (100, 200), (20, 100), (20, 200),
            (50, 200), (100, 400), (200, 400), (20, 400), (50, 400)
        ]
        # Linear regression periods (in months, converted to days)
        self.lr_periods = [3, 4, 5, 6, 7, 8, 9, 12, 15, 18]
        
        # Emotion indicator parameters
        self.rsi_periods = [5, 8, 11, 14, 17, 20]
        self.candle_periods = [3, 6, 9, 12, 15, 18]
        
        # Numerical stability constants
        self.eps = 1e-10
        self.max_value = 1e6
    
    def safe_divide(self, numerator: float, denominator: float, default: float = 0.0) -> float:
        """Safe division with overflow and zero-division protection"""
        if abs(denominator) < self.eps:
            return default
        
        result = numerator / denominator
        return np.clip(result, -self.max_value, self.max_value)
    
    def validate_prices(self, prices: np.ndarray) -> np.ndarray:
        """Validate and clean price data"""
        # Convert to float64 for better precision
        prices = np.asarray(prices, dtype=np.float64)
        
        # Replace infinite values with NaN
        prices = np.where(np.isfinite(prices), prices, np.nan)
        
        # Clamp extreme values
        valid_mask = ~np.isnan(prices)
        if np.any(valid_mask):
            prices = np.where(valid_mask, 
                            np.clip(prices, -self.max_value, self.max_value), 
                            prices)
        
        return prices
    
    def calculate_roc_signal(self, prices: np.ndarray, period: int) -> np.ndarray:
        """Calculate Rate of Change signal"""
        signals = np.zeros_like(prices)
        
        for i in range(period, len(prices)):
            current_price = prices[i]
            past_price = prices[i - period]
            
            if current_price > past_price:
                signals[i] = 1.0
            elif current_price < past_price:
                signals[i] = -1.0
            else:
                signals[i] = 0.0
                
        return signals
    
    def calculate_sma(self, prices: np.ndarray, period: int) -> np.ndarray:
        """Calculate Simple Moving Average with numerical stability"""
        if len(prices) < period:
            return np.full_like(prices, np.nan)
            
        sma = np.full_like(prices, np.nan, dtype=np.float64)
        
        for i in range(period - 1, len(prices)):
            window = prices[i - period + 1:i + 1]
            # Skip if any NaN values in window
            if not np.isnan(window).any():
                sma[i] = np.mean(window)
            
        return sma
    
    def calculate_sma_signal(self, prices: np.ndarray, period: int) -> np.ndarray:
        """Calculate SMA signal"""
        sma = self.calculate_sma(prices, period)
        signals = np.zeros_like(prices)
        
        for i in range(len(prices)):
            if not np.isnan(sma[i]):
                if prices[i] > sma[i]:
                    signals[i] = 1.0
                elif prices[i] < sma[i]:
                    signals[i] = -1.0
                else:
                    signals[i] = 0.0
                    
        return signals
    
    def calculate_crossover_signal(self, prices: np.ndarray, short_period: int, long_period: int) -> np.ndarray:
        """Calculate crossover system signal"""
        short_sma = self.calculate_sma(prices, short_period)
        long_sma = self.calculate_sma(prices, long_period)
        signals = np.zeros_like(prices)
        
        for i in range(len(prices)):
            if not (np.isnan(short_sma[i]) or np.isnan(long_sma[i])):
                if short_sma[i] > long_sma[i]:
                    signals[i] = 1.0
                elif short_sma[i] < long_sma[i]:
                    signals[i] = -1.0
                else:
                    signals[i] = 0.0
                    
        return signals
    
    def calculate_linear_regression_slope(self, prices: np.ndarray, period: int) -> Tuple[np.ndarray, np.ndarray]:
        """Calculate linear regression slope and standard error using robust numerical methods"""
        slopes = np.full_like(prices, np.nan)
        slope_errors = np.full_like(prices, np.nan)
        
        for i in range(period - 1, len(prices)):
            price_window = prices[i - period + 1:i + 1]
            
            # Skip if any NaN values in price window
            if np.isnan(price_window).any():
                continue
            
            # Use normalized x values to avoid overflow
            x_values = np.arange(period, dtype=np.float64)
            
            # Normalize data to prevent overflow
            # Center x values around 0
            x_centered = x_values - np.mean(x_values)
            
            # Center and scale y values to prevent overflow
            y_mean = np.mean(price_window)
            y_centered = price_window - y_mean
            
            try:
                # Calculate slope using centered values
                sum_x2 = np.sum(x_centered ** 2)
                sum_xy = np.sum(x_centered * y_centered)
                
                if sum_x2 > 1e-12:  # Avoid division by near-zero
                    slope = sum_xy / sum_x2
                    
                    # Calculate slope standard error
                    y_pred = slope * x_centered + y_mean
                    residuals = price_window - y_pred
                    mse = np.mean(residuals ** 2)
                    
                    if mse > 0 and sum_x2 > 0:
                        slope_se = np.sqrt(mse / sum_x2)
                        
                        slopes[i] = slope
                        slope_errors[i] = slope_se
                    
            except (OverflowError, FloatingPointError, ZeroDivisionError):
                # Skip this calculation if numerical issues occur
                continue
        
        return slopes, slope_errors
    
    def calculate_lr_signal(self, prices: np.ndarray, period_months: int) -> np.ndarray:
        """Calculate Linear Regression signal"""
        period_days = period_months * 21  # Convert months to approximate trading days
        slopes, slope_errors = self.calculate_linear_regression_slope(prices, period_days)
        signals = np.zeros_like(prices)
        
        for i in range(len(prices)):
            if not (np.isnan(slopes[i]) or np.isnan(slope_errors[i])):
                if abs(slopes[i]) > slope_errors[i]:
                    if slopes[i] > 0:
                        signals[i] = 1.0
                    else:
                        signals[i] = -1.0
                else:
                    signals[i] = 0.0
                    
        return signals
    
    def calculate_rsi(self, prices: np.ndarray, period: int) -> np.ndarray:
        """Calculate RSI indicator with numerical stability"""
        if len(prices) < period + 1:
            return np.full_like(prices, np.nan)
            
        deltas = np.diff(prices)
        gains = np.where(deltas > 0, deltas, 0.0)
        losses = np.where(deltas < 0, -deltas, 0.0)
        
        # Calculate initial average gain and loss
        avg_gains = np.full(len(prices), np.nan, dtype=np.float64)
        avg_losses = np.full(len(prices), np.nan, dtype=np.float64)
        
        if len(gains) >= period:
            avg_gains[period] = np.mean(gains[:period])
            avg_losses[period] = np.mean(losses[:period])
            
            # Calculate smoothed averages using exponential smoothing
            alpha = 1.0 / period
            for i in range(period + 1, len(prices)):
                avg_gains[i] = alpha * gains[i-1] + (1 - alpha) * avg_gains[i-1]
                avg_losses[i] = alpha * losses[i-1] + (1 - alpha) * avg_losses[i-1]
        
        # Calculate RSI with numerical stability
        rsi = np.full_like(prices, np.nan, dtype=np.float64)
        eps = 1e-10  # Small epsilon to prevent division by zero
        
        for i in range(len(prices)):
            if not (np.isnan(avg_gains[i]) or np.isnan(avg_losses[i])):
                avg_loss = max(avg_losses[i], eps)  # Prevent division by zero
                rs = avg_gains[i] / avg_loss
                
                # Clamp RS to reasonable range to prevent overflow
                rs = np.clip(rs, 0, 1e6)
                rsi[i] = 100.0 - (100.0 / (1.0 + rs))
        
        return rsi
    
    def calculate_rescaled_rsi(self, prices: np.ndarray, period: int) -> np.ndarray:
        """Calculate rescaled RSI (from [0,100] to [-1,1])"""
        rsi = self.calculate_rsi(prices, period)
        rescaled_rsi = 2.0 * (rsi / 100.0) - 1.0
        return rescaled_rsi
    
    def calculate_rescaled_candle_range(self, high: np.ndarray, low: np.ndarray, 
                                     close: np.ndarray, period: int) -> np.ndarray:
        """Calculate rescaled candle range indicator"""
        candle_range = np.full_like(close, np.nan)
        
        for i in range(period - 1, len(close)):
            window_high = np.max(high[i - period + 1:i + 1])
            window_low = np.min(low[i - period + 1:i + 1])
            
            if window_high != window_low:
                candle_range[i] = 2.0 * (close[i] - window_low) / (window_high - window_low) - 1.0
            else:
                candle_range[i] = 0.0
                
        return candle_range
    
    def calculate_trend_score(self, prices: np.ndarray) -> np.ndarray:
        """Calculate comprehensive trend score from 40 indicators"""
        # Validate input prices
        prices = self.validate_prices(prices)
        
        # Check minimum data requirement (at least 600 data points for longest period)
        min_required = max(self.roc_periods + self.sma_periods + [400] + [p * 21 for p in self.lr_periods])
        if len(prices) < min_required:
            logger.warning(f"数据不足: 需要至少 {min_required} 个数据点，但只有 {len(prices)} 个")
            return np.full_like(prices, np.nan)
        
        all_signals = []
        
        # ROC signals (10 indicators)
        for period in self.roc_periods:
            signals = self.calculate_roc_signal(prices, period)
            all_signals.append(signals)
        
        # SMA signals (10 indicators)
        for period in self.sma_periods:
            signals = self.calculate_sma_signal(prices, period)
            all_signals.append(signals)
        
        # Crossover signals (10 indicators)
        for short, long in self.crossover_pairs:
            signals = self.calculate_crossover_signal(prices, short, long)
            all_signals.append(signals)
        
        # Linear regression signals (10 indicators)
        for months in self.lr_periods:
            signals = self.calculate_lr_signal(prices, months)
            all_signals.append(signals)
        
        # Calculate average trend score with safety checks
        if not all_signals:
            # No signals calculated, return array of NaN
            return np.full_like(prices, np.nan)
        
        all_signals = np.array(all_signals)
        
        # Check if we have valid data
        if all_signals.size == 0:
            return np.full_like(prices, np.nan)
        
        # Calculate mean, handling empty slices
        with np.errstate(invalid='ignore'):
            trend_score = np.nanmean(all_signals, axis=0)
        
        # If all values are NaN, the result might be NaN array
        if np.all(np.isnan(trend_score)):
            logger.warning("所有趋势指标都返回NaN值，可能是数据不足")
        
        return trend_score
    
    def calculate_emotion_index(self, high: np.ndarray, low: np.ndarray, close: np.ndarray) -> np.ndarray:
        """Calculate comprehensive emotion index from 12 oscillators"""
        # Validate input data
        high = self.validate_prices(high)
        low = self.validate_prices(low)
        close = self.validate_prices(close)
        
        # Check minimum data requirement
        min_required = max(self.rsi_periods + self.candle_periods)
        if len(close) < min_required * 2:  # Need extra buffer for RSI calculation
            logger.warning(f"情绪指数数据不足: 需要至少 {min_required * 2} 个数据点，但只有 {len(close)} 个")
            return np.full_like(close, np.nan)
        
        all_oscillators = []
        
        # RSI oscillators (6 indicators)
        for period in self.rsi_periods:
            oscillator = self.calculate_rescaled_rsi(close, period)
            all_oscillators.append(oscillator)
        
        # Candle range oscillators (6 indicators)
        for period in self.candle_periods:
            oscillator = self.calculate_rescaled_candle_range(high, low, close, period)
            all_oscillators.append(oscillator)
        
        # Calculate average emotion index with safety checks
        if not all_oscillators:
            # No oscillators calculated, return array of NaN
            return np.full_like(close, np.nan)
        
        all_oscillators = np.array(all_oscillators)
        
        # Check if we have valid data
        if all_oscillators.size == 0:
            return np.full_like(close, np.nan)
        
        # Calculate mean, handling empty slices
        with np.errstate(invalid='ignore'):
            emotion_index = np.nanmean(all_oscillators, axis=0)
        
        # If all values are NaN, the result might be NaN array
        if np.all(np.isnan(emotion_index)):
            logger.warning("所有情绪振荡器都返回NaN值，可能是数据不足")
        
        return emotion_index
    
    def calculate_ratio_trend_score(self, stock_prices: np.ndarray, benchmark_prices: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """Calculate ratio chart and its trend score for benchmarking"""
        # Validate inputs
        stock_prices = self.validate_prices(stock_prices)
        benchmark_prices = self.validate_prices(benchmark_prices)
        
        # Calculate ratio chart with safe division
        ratio_chart = np.full_like(stock_prices, np.nan)
        
        for i in range(len(stock_prices)):
            if not (np.isnan(stock_prices[i]) or np.isnan(benchmark_prices[i])):
                ratio_chart[i] = self.safe_divide(stock_prices[i], benchmark_prices[i], np.nan)
        
        # Calculate trend score for ratio
        ratio_trend = self.calculate_trend_score(ratio_chart)
        
        return ratio_chart, ratio_trend
    
    def calculate_joint_trend_score(self, stock_trend: np.ndarray, ratio_trend: np.ndarray) -> np.ndarray:
        """Calculate joint trend score combining stock and ratio trends"""
        joint_trend = np.zeros_like(stock_trend)
        
        for i in range(len(stock_trend)):
            stock_val = stock_trend[i]
            ratio_val = ratio_trend[i]
            
            # Check if both trends have same sign
            if stock_val > 0 and ratio_val > 0:
                joint_trend[i] = min(abs(stock_val), abs(ratio_val))
            elif stock_val < 0 and ratio_val < 0:
                joint_trend[i] = -min(abs(stock_val), abs(ratio_val))
            else:
                joint_trend[i] = 0.0
                
        return joint_trend

def test_technical_indicators():
    """Test function for technical indicators"""
    # Create sample data
    np.random.seed(42)
    prices = np.cumsum(np.random.randn(1000) * 0.01) + 100
    high = prices + np.random.rand(1000) * 2
    low = prices - np.random.rand(1000) * 2
    
    ti = TechnicalIndicators()
    
    # Test trend score calculation
    trend_score = ti.calculate_trend_score(prices)
    logger.info(f"Trend score range: [{np.nanmin(trend_score):.3f}, {np.nanmax(trend_score):.3f}]")
    
    # Test emotion index calculation
    emotion_index = ti.calculate_emotion_index(high, low, prices)
    logger.info(f"Emotion index range: [{np.nanmin(emotion_index):.3f}, {np.nanmax(emotion_index):.3f}]")
    
    return trend_score, emotion_index

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    test_technical_indicators()