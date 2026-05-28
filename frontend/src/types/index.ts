// TET Framework Types

export interface APIResponse<T = any> {
  success: boolean;
  message: string;
  timestamp: string;
  data?: T;
  error_code?: number;
}

export interface LeaderboardItem {
  rank: number;
  symbol: string;
  score: number;
  signal_type: string;
  confidence: number;
  price: number;
  explanation: string;
  updated_at: string;
  anchored_trend: number;
  emotion_index: number;
  timing_indicator: number;
}

export interface VolatilityItem {
  rank: number;
  symbol: string;
  level: string;
  atr_24h_pct: number;
  io_24h: number;
  io_4h: number;
  turnover_24h_raw: number;
  current_price: number;
  timeframe_minutes: number;
  calculated_at: string;
}

export interface MarketRegimeData {
  dominant_regime: string;
  market_health: string;
  regime_distribution: Record<string, number>;
  emotion_change_rate: number;
  filtered_rate: number;
  data_available: boolean;
}

export interface EmotionData {
  sentiment_bias: string;
  volatility_level: string;
  mean_emotion: number;
  std_emotion: number;
  data_available: boolean;
}

export interface TimeframeData extends MarketRegimeData, EmotionData {
  symbols_count: number;
  buy_signals: number;
  sell_signals: number;
  neutral_signals: number;
  avg_anchored_trend: number;
}

export interface MarketOverview {
  summary: {
    total_symbols: number;
    avg_emotion_index: number;
    avg_anchored_trend: number;
    theoretical_timing: number;
    dominant_regime: string;
    market_health: string;
    emotion_change_rate: number;
    filtered_rate: number;
    sentiment_bias: string;
    volatility_level: string;
    emotion_std: number;
  };
  timeframes: Record<string, TimeframeData>;
}

export type SignalType = 'buy' | 'sell' | 'all';
export type Timeframe = 'daily' | '60' | '30' | '15' | '5' | '1';

// 刷新设置类型
export interface RefreshSettings {
  enabled: boolean;
  interval: number;
  countdown: number;
}

export interface AppStore {
  timeframeBySignal: Record<SignalType, Timeframe>;
  selectedSignalType: SignalType;
  refreshSettings: RefreshSettings;

  setSignalTimeframe: (type: SignalType, timeframe: Timeframe) => void;
  setSelectedSignalType: (type: SignalType) => void;
  setRefreshSettings: (settings: Partial<RefreshSettings>) => void;
  toggleRefresh: () => void;
  updateCountdown: (countdown: number) => void;
}

// 股票详情页相关类型定义
export interface SymbolOverview {
  symbol: string;
  timeframe: string;
  data_available: boolean;
  signal_type: string;
  confidence: number;
  price: number;
  explanation: string;
  anchored_trend: number;
  emotion_index: number;
  timing_indicator: number;
  calculated_at: string;
  volatility: {
    level: string;
    atr_24h_pct: number;
    io_24h: number;
    turnover_24h: number;
  };
}

export interface PriceHistoryItem {
  timestamp: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

export interface SignalHistoryItem {
  timestamp: string;
  signal_type: string;
  confidence: number;
  price: number;
  anchored_trend: number;
  emotion_index: number;
  timing_indicator: number;
  explanation: string;
}

export interface EmotionHistoryItem {
  timestamp: string;
  emotion_index: number;
  emotion_change: number;
  volatility_level: string;
  sentiment_bias: string;
  anchored_trend: number;
}

export interface OpenInterestItem {
  timestamp: string;
  open_interest: number;
  oi_change: number;
  oi_change_pct: number;
  price: number;
}

// 持仓排行榜项（用于排行榜组件）
export interface OpenInterestRankingItem {
  rank: number;
  symbol: string;
  current_price: number;
  open_interest: number;
  turnover_24h: number;
  turnover_24h_norm: number;
  io_15m: number;
  io_1h: number;
  io_4h: number;
  io_24h: number;
  atr_24h_pct: number;
  volatility_level: string;
  volatility_score: number;
  calculated_at: string;
  timeframe_minutes: number;
}

export interface LiquidationItem {
  timestamp: string;
  liquidation_long: number;
  liquidation_short: number;
  total_liquidation: number;
  price: number;
}

// 爆仓排行榜项（用于 LiquidationRanking 组件）
export interface LiquidationRankingItem {
  rank: number;
  symbol: string;
  liquidation_volume_24h: number;
  liquidation_count_24h: number;
  avg_liquidation_amount: number;
  liquidation_type: string; // 'long' | 'short' | 'both'
  price_impact: number; // -1..1, 正负代表方向
}

export interface ScanHistoryItem {
  timestamp: string;
  scan_score: number;
  trend_strength: number;
  emotion_strength: number;
  timing_quality: number;
  confidence_level: number;
}

export interface OrderbookItem {
  timestamp: string;
  bid_strength: number;
  ask_strength: number;
  spread: number;
  imbalance: number;
  depth_ratio: number;
  price: number;
}
