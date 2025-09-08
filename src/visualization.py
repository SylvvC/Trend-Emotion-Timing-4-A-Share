"""
Visualization Module for Trend-Emotion-Timing Framework
Creates charts and visualizations based on Dr. Oliver Reiss's research
"""

import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np
import pandas as pd
import logging
from typing import Dict, List, Optional, Tuple
from datetime import datetime
import seaborn as sns

logger = logging.getLogger(__name__)

# Set style
plt.style.use('seaborn-v0_8')
sns.set_palette("husl")

class TETVisualizer:
    """
    Visualization tools for Trend-Emotion-Timing Framework
    """
    
    def __init__(self, figsize: Tuple[int, int] = (12, 8)):
        self.figsize = figsize
        self.colors = {
            'uptrend': '#2E8B57',      # Sea Green
            'downtrend': '#DC143C',    # Crimson
            'neutral': '#708090',      # Slate Gray
            'buy_signal': '#00FF00',   # Lime
            'sell_signal': '#FF0000',  # Red
            'timing_zone': '#FFD700',  # Gold
            'emotion_line': '#4169E1', # Royal Blue
            'trend_line': '#FF6347'    # Tomato
        }
    
    def create_trend_emotion_scatter(self, indicators: Dict, symbol: str, 
                                   save_path: Optional[str] = None) -> plt.Figure:
        """
        Create the signature Trend-Emotion scatter plot
        
        Args:
            indicators: Dictionary with calculated indicators
            symbol: Symbol name for title
            save_path: Optional path to save the plot
            
        Returns:
            matplotlib Figure object
        """
        fig, ax = plt.subplots(figsize=self.figsize)
        
        anchored_trend = indicators['anchored_trend']
        emotion_index = indicators['emotion_index']
        timing_indicator = indicators['timing_indicator']
        
        # Remove NaN values
        valid_mask = ~(np.isnan(anchored_trend) | np.isnan(emotion_index))
        if not np.any(valid_mask):
            logger.warning("No valid data points for scatter plot")
            return fig
        
        x = anchored_trend[valid_mask]
        y = emotion_index[valid_mask]
        timing = timing_indicator[valid_mask]
        
        # Create scatter plot with color-coded timing indicator
        scatter = ax.scatter(x, y, c=timing, cmap='RdYlGn', 
                           s=50, alpha=0.7, edgecolors='black', linewidth=0.5)
        
        # Add colorbar
        cbar = plt.colorbar(scatter, ax=ax)
        cbar.set_label('Timing Indicator', fontsize=12)
        
        # Draw quadrant lines
        ax.axhline(y=0, color='black', linestyle='-', alpha=0.3)
        ax.axvline(x=0, color='black', linestyle='-', alpha=0.3)
        
        # Highlight timing zones (|timing| > 1.0)
        # Strong buy zone: upper right (positive trend, negative emotion)
        ax.fill_between([0.5, 1], [-1, -1], [0, 0], alpha=0.2, color=self.colors['buy_signal'], 
                       label='Strong Buy Zone (Uptrend + Oversold)')
        
        # Strong sell zone: lower left (negative trend, positive emotion)
        ax.fill_between([-1, -0.5], [0, 0], [1, 1], alpha=0.2, color=self.colors['sell_signal'], 
                       label='Strong Sell Zone (Downtrend + Overbought)')
        
        # Trend regions
        ax.axvspan(0.5, 1, alpha=0.1, color=self.colors['uptrend'], label='Uptrend Region')
        ax.axvspan(-1, -0.5, alpha=0.1, color=self.colors['downtrend'], label='Downtrend Region')
        
        # Emotion regions
        ax.axhspan(0.5, 1, alpha=0.1, color='red', label='Overbought Region')
        ax.axhspan(-1, -0.5, alpha=0.1, color='green', label='Oversold Region')
        
        # Latest point
        if len(x) > 0:
            ax.scatter(x[-1], y[-1], s=200, c='yellow', marker='*', 
                      edgecolors='black', linewidth=2, label='Current Position', zorder=5)
        
        ax.set_xlabel('Anchored Trend Score', fontsize=12)
        ax.set_ylabel('Emotion Index', fontsize=12)
        ax.set_title(f'Trend-Emotion Chart for {symbol}', fontsize=14, fontweight='bold')
        
        # Set axis limits
        ax.set_xlim(-1.1, 1.1)
        ax.set_ylim(-1.1, 1.1)
        
        # Add grid
        ax.grid(True, alpha=0.3)
        
        # Add legend
        ax.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            logger.info(f"Saved scatter plot to {save_path}")
        
        return fig
    
    def create_time_series_plot(self, indicators: Dict, symbol: str, 
                              save_path: Optional[str] = None) -> plt.Figure:
        """
        Create time series plots of all indicators
        
        Args:
            indicators: Dictionary with calculated indicators
            symbol: Symbol name for title
            save_path: Optional path to save the plot
            
        Returns:
            matplotlib Figure object
        """
        fig, axes = plt.subplots(4, 1, figsize=(self.figsize[0], self.figsize[1] * 1.5))
        
        datetime_index = indicators.get('datetime')
        if datetime_index is None:
            logger.warning("No datetime information available for time series plot")
            return fig
        
        # Plot 1: Trend Score and Anchored Trend
        axes[0].plot(datetime_index, indicators['trend_score'], 
                    label='Trend Score', color=self.colors['trend_line'], linewidth=2)
        axes[0].plot(datetime_index, indicators['anchored_trend'], 
                    label='Anchored Trend', color=self.colors['uptrend'], linewidth=2)
        axes[0].axhline(y=0, color='black', linestyle='--', alpha=0.5)
        axes[0].axhline(y=0.5, color='green', linestyle=':', alpha=0.7, label='Trend Threshold')
        axes[0].axhline(y=-0.5, color='red', linestyle=':', alpha=0.7)
        axes[0].set_ylabel('Trend Score')
        axes[0].set_title(f'{symbol} - Trend Analysis')
        axes[0].legend()
        axes[0].grid(True, alpha=0.3)
        
        # Plot 2: Emotion Index
        axes[1].plot(datetime_index, indicators['emotion_index'], 
                    label='Emotion Index', color=self.colors['emotion_line'], linewidth=2)
        axes[1].axhline(y=0, color='black', linestyle='--', alpha=0.5)
        axes[1].axhline(y=0.5, color='red', linestyle=':', alpha=0.7, label='Overbought')
        axes[1].axhline(y=-0.5, color='green', linestyle=':', alpha=0.7, label='Oversold')
        axes[1].fill_between(datetime_index, 0.5, 1, alpha=0.2, color='red')
        axes[1].fill_between(datetime_index, -1, -0.5, alpha=0.2, color='green')
        axes[1].set_ylabel('Emotion Index')
        axes[1].set_title('Market Emotion Analysis')
        axes[1].legend()
        axes[1].grid(True, alpha=0.3)
        
        # Plot 3: Timing Indicator
        timing = indicators['timing_indicator']
        colors = np.where(timing > 1, 'green', np.where(timing < -1, 'red', 'gray'))
        
        for i in range(len(timing) - 1):
            if not np.isnan(timing[i]):
                color = 'green' if timing[i] > 1 else 'red' if timing[i] < -1 else 'gray'
                axes[2].plot([datetime_index[i], datetime_index[i+1]], [timing[i], timing[i+1]], 
                           color=color, linewidth=2)
        
        axes[2].axhline(y=0, color='black', linestyle='--', alpha=0.5)
        axes[2].axhline(y=1, color='green', linestyle=':', alpha=0.7, label='Buy Signal')
        axes[2].axhline(y=-1, color='red', linestyle=':', alpha=0.7, label='Sell Signal')
        axes[2].fill_between(datetime_index, 1, 2, alpha=0.2, color='green')
        axes[2].fill_between(datetime_index, -2, -1, alpha=0.2, color='red')
        axes[2].set_ylabel('Timing Indicator')
        axes[2].set_title('Trading Timing Signals')
        axes[2].legend()
        axes[2].grid(True, alpha=0.3)
        
        # Plot 4: Signal Zones
        # Create signal strength visualization
        signal_strength = np.abs(timing)
        axes[3].fill_between(datetime_index, 0, signal_strength, 
                           color=self.colors['timing_zone'], alpha=0.6, label='Signal Strength')
        
        # Mark specific signal points
        strong_buy_mask = timing > 1
        strong_sell_mask = timing < -1
        
        if np.any(strong_buy_mask):
            axes[3].scatter(datetime_index[strong_buy_mask], signal_strength[strong_buy_mask],
                          color='green', s=100, marker='^', label='Strong Buy', zorder=5)
        
        if np.any(strong_sell_mask):
            axes[3].scatter(datetime_index[strong_sell_mask], signal_strength[strong_sell_mask],
                          color='red', s=100, marker='v', label='Strong Sell', zorder=5)
        
        axes[3].set_ylabel('Signal Strength')
        axes[3].set_xlabel('Date')
        axes[3].set_title('Signal Strength Over Time')
        axes[3].legend()
        axes[3].grid(True, alpha=0.3)
        
        # Format x-axis for all subplots based on data range
        date_range = (datetime_index[-1] - datetime_index[0]).days
        
        for ax in axes:
            if date_range <= 7:  # 1 week or less
                ax.xaxis.set_major_formatter(mdates.DateFormatter('%m-%d %H:%M'))
                ax.xaxis.set_major_locator(mdates.HourLocator(interval=6))
            elif date_range <= 30:  # 1 month or less
                ax.xaxis.set_major_formatter(mdates.DateFormatter('%m-%d'))
                ax.xaxis.set_major_locator(mdates.DayLocator(interval=3))
            elif date_range <= 90:  # 3 months or less
                ax.xaxis.set_major_formatter(mdates.DateFormatter('%m-%d'))
                ax.xaxis.set_major_locator(mdates.WeekdayLocator())
            elif date_range <= 365:  # 1 year or less
                ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m'))
                ax.xaxis.set_major_locator(mdates.MonthLocator())
            else:  # More than 1 year
                ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m'))
                ax.xaxis.set_major_locator(mdates.MonthLocator(interval=2))
            
            plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha='right')
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            logger.info(f"Saved time series plot to {save_path}")
        
        return fig
    
    def create_portfolio_overview(self, portfolio_results: Dict, 
                                save_path: Optional[str] = None) -> plt.Figure:
        """
        Create portfolio overview visualization
        
        Args:
            portfolio_results: Results from portfolio analysis
            save_path: Optional path to save the plot
            
        Returns:
            matplotlib Figure object
        """
        fig, axes = plt.subplots(2, 2, figsize=(15, 12))
        
        individual_results = portfolio_results.get('individual_results', {})
        portfolio_summary = portfolio_results.get('portfolio_summary', {})
        
        # Plot 1: Current Position Scatter for all symbols
        ax1 = axes[0, 0]
        
        positions_x, positions_y, symbols, colors = [], [], [], []
        
        for symbol, data in individual_results.items():
            if 'error' not in data and 'summary' in data:
                summary = data['summary']
                if 'current_anchored_trend' in summary and 'current_emotion_index' in summary:
                    if summary['current_anchored_trend'] is not None and summary['current_emotion_index'] is not None:
                        positions_x.append(summary['current_anchored_trend'])
                        positions_y.append(summary['current_emotion_index'])
                        symbols.append(symbol)
                        
                        # Color based on signal type
                        latest_signal = summary.get('latest_signal', {}).get('signal_type', 'NEUTRAL')
                        if 'BUY' in latest_signal:
                            colors.append('green')
                        elif 'SELL' in latest_signal:
                            colors.append('red')
                        else:
                            colors.append('gray')
        
        if positions_x:
            scatter = ax1.scatter(positions_x, positions_y, c=colors, s=100, alpha=0.7, edgecolors='black')
            
            # Add symbol labels
            for i, symbol in enumerate(symbols):
                ax1.annotate(symbol.replace('/USDT', ''), (positions_x[i], positions_y[i]),
                           xytext=(5, 5), textcoords='offset points', fontsize=8)
        
        ax1.set_xlabel('Anchored Trend Score')
        ax1.set_ylabel('Emotion Index')
        ax1.set_title('Portfolio Current Positions')
        ax1.axhline(y=0, color='black', linestyle='--', alpha=0.5)
        ax1.axvline(x=0, color='black', linestyle='--', alpha=0.5)
        ax1.grid(True, alpha=0.3)
        ax1.set_xlim(-1.1, 1.1)
        ax1.set_ylim(-1.1, 1.1)
        
        # Plot 2: Signal Distribution
        ax2 = axes[0, 1]
        
        if 'current_signals' in portfolio_summary:
            signal_types = [signal['signal_type'] for signal in portfolio_summary['current_signals'].values()]
            signal_counts = pd.Series(signal_types).value_counts()
            
            colors_map = {
                'STRONG_BUY': 'darkgreen',
                'BUY': 'green',
                'NEUTRAL': 'gray',
                'SELL': 'red',
                'STRONG_SELL': 'darkred'
            }
            
            bar_colors = [colors_map.get(signal, 'gray') for signal in signal_counts.index]
            bars = ax2.bar(signal_counts.index, signal_counts.values, color=bar_colors, alpha=0.7)
            
            # Add value labels on bars
            for bar in bars:
                height = bar.get_height()
                ax2.annotate(f'{height}',
                           xy=(bar.get_x() + bar.get_width() / 2, height),
                           xytext=(0, 3), textcoords="offset points",
                           ha='center', va='bottom')
        
        ax2.set_title('Signal Distribution Across Portfolio')
        ax2.set_ylabel('Number of Symbols')
        plt.setp(ax2.xaxis.get_majorticklabels(), rotation=45)
        
        # Plot 3: Trend Distribution
        ax3 = axes[1, 0]
        
        if 'trend_distribution' in portfolio_summary:
            trend_dist = portfolio_summary['trend_distribution']
            
            trend_colors = {
                'STRONG_UPTREND': 'darkgreen',
                'WEAK_UPTREND': 'lightgreen',
                'SIDEWAYS': 'gray',
                'WEAK_DOWNTREND': 'lightcoral',
                'STRONG_DOWNTREND': 'darkred'
            }
            
            pie_colors = [trend_colors.get(trend, 'gray') for trend in trend_dist.keys()]
            wedges, texts, autotexts = ax3.pie(trend_dist.values(), labels=trend_dist.keys(),
                                             colors=pie_colors, autopct='%1.1f%%', startangle=90)
        
        ax3.set_title('Trend Distribution')
        
        # Plot 4: Portfolio Summary Stats
        ax4 = axes[1, 1]
        ax4.axis('off')  # Remove axes for text display
        
        # Create summary text
        summary_text = "Portfolio Summary\n" + "="*20 + "\n\n"
        
        if 'portfolio_signals' in portfolio_summary:
            signals = portfolio_summary['portfolio_signals']
            summary_text += f"Buy Candidates: {signals.get('buy_candidates_count', 0)}\n"
            summary_text += f"Sell Candidates: {signals.get('sell_candidates_count', 0)}\n"
            summary_text += f"Neutral: {signals.get('neutral_count', 0)}\n\n"
        
        if 'buy_candidates' in portfolio_summary:
            summary_text += "Top Buy Candidates:\n"
            for candidate in portfolio_summary['buy_candidates'][:5]:  # Top 5
                summary_text += f"• {candidate}\n"
            summary_text += "\n"
        
        if 'sell_candidates' in portfolio_summary:
            summary_text += "Top Sell Candidates:\n"
            for candidate in portfolio_summary['sell_candidates'][:5]:  # Top 5
                summary_text += f"• {candidate}\n"
        
        ax4.text(0.1, 0.9, summary_text, transform=ax4.transAxes, fontsize=12,
                verticalalignment='top', fontfamily='monospace')
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            logger.info(f"Saved portfolio overview to {save_path}")
        
        return fig
    
    def create_signal_performance_chart(self, indicators: Dict, symbol: str,
                                      save_path: Optional[str] = None) -> plt.Figure:
        """
        Create signal performance analysis chart
        
        Args:
            indicators: Dictionary with calculated indicators  
            symbol: Symbol name for title
            save_path: Optional path to save the plot
            
        Returns:
            matplotlib Figure object
        """
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=self.figsize)
        
        # Analyze signal performance if signals exist
        signals = indicators.get('signals', [])
        if not signals:
            ax1.text(0.5, 0.5, 'No signals available for analysis', 
                    ha='center', va='center', transform=ax1.transAxes, fontsize=14)
            ax2.text(0.5, 0.5, 'No signals available for analysis', 
                    ha='center', va='center', transform=ax2.transAxes, fontsize=14)
            return fig
        
        # Extract signal data
        signal_times = [s['index'] for s in signals]
        signal_strengths = [s['signal_strength'] for s in signals]
        signal_types = [s['signal_type'] for s in signals]
        
        # Plot 1: Signal strength over time
        color_map = {'STRONG_BUY': 'darkgreen', 'BUY': 'green', 'NEUTRAL': 'gray', 
                    'SELL': 'red', 'STRONG_SELL': 'darkred'}
        colors = [color_map.get(st, 'gray') for st in signal_types]
        
        scatter = ax1.scatter(signal_times, signal_strengths, c=colors, s=50, alpha=0.7, edgecolors='black')
        ax1.set_ylabel('Signal Strength')
        ax1.set_title(f'{symbol} - Signal Strength Analysis')
        ax1.grid(True, alpha=0.3)
        
        # Add horizontal line at strong signal threshold
        ax1.axhline(y=1.0, color='black', linestyle='--', alpha=0.7, label='Strong Signal Threshold')
        ax1.legend()
        
        # Plot 2: Signal type distribution over time (stacked bar)
        # Group signals by time windows
        window_size = max(1, len(signals) // 20)  # 20 time windows
        
        time_windows = []
        window_labels = []
        signal_counts = {'STRONG_BUY': [], 'BUY': [], 'NEUTRAL': [], 'SELL': [], 'STRONG_SELL': []}
        
        for i in range(0, len(signals), window_size):
            window_signals = signals[i:i+window_size]
            window_signal_types = [s['signal_type'] for s in window_signals]
            
            time_windows.append(i)
            window_labels.append(f'{i}-{min(i+window_size-1, len(signals)-1)}')
            
            for signal_type in signal_counts.keys():
                signal_counts[signal_type].append(window_signal_types.count(signal_type))
        
        # Create stacked bar chart
        bottom = np.zeros(len(time_windows))
        for signal_type, counts in signal_counts.items():
            color = color_map.get(signal_type, 'gray')
            ax2.bar(time_windows, counts, bottom=bottom, label=signal_type, color=color, alpha=0.7)
            bottom += counts
        
        ax2.set_xlabel('Time Window')
        ax2.set_ylabel('Signal Count')
        ax2.set_title('Signal Distribution Over Time')
        ax2.legend()
        ax2.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            logger.info(f"Saved signal performance chart to {save_path}")
        
        return fig

def test_visualization():
    """Test visualization functions with sample data"""
    logger.info("Testing TET Visualization...")
    
    # Create sample indicators data
    n_points = 100
    np.random.seed(42)
    
    sample_indicators = {
        'anchored_trend': np.random.randn(n_points) * 0.5,
        'emotion_index': np.random.randn(n_points) * 0.4,
        'timing_indicator': np.random.randn(n_points) * 1.2,
        'trend_score': np.random.randn(n_points) * 0.6,
        'datetime': pd.date_range('2023-01-01', periods=n_points, freq='D'),
        'signals': [
            {'signal_type': 'BUY', 'signal_strength': 0.8, 'index': i} 
            for i in range(0, n_points, 10)
        ]
    }
    
    visualizer = TETVisualizer()
    
    # Test scatter plot
    fig1 = visualizer.create_trend_emotion_scatter(sample_indicators, "TEST/USDT")
    plt.show()
    
    # Test time series plot
    fig2 = visualizer.create_time_series_plot(sample_indicators, "TEST/USDT")
    plt.show()
    
    logger.info("Visualization tests completed")

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    test_visualization()