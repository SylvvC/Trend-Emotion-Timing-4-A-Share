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
  score: number;
  level: string;
  atr_24h_pct: number;
  io_24h: number;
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
export type Timeframe = '15m' | '1h' | '4h' | '1d';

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
