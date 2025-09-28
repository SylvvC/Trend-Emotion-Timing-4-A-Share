import axios, { type AxiosResponse } from 'axios';
import type {
  APIResponse,
  LeaderboardItem,
  VolatilityItem,
  MarketOverview,
  SignalType,
  Timeframe,
  OpenInterestRankingItem
} from '../types';

// In dev, use same-origin requests so Vite proxy can forward to the backend.
// In production, use the configured base URL.
const isDev = import.meta.env.DEV;
const API_BASE_URL = isDev ? '' : (import.meta.env.VITE_API_BASE_URL || '');

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// 请求拦截器
apiClient.interceptors.request.use(
  (config) => {
    console.log(`API Request: ${config.method?.toUpperCase()} ${config.url}`);
    return config;
  },
  (error) => {
    console.error('API Request Error:', error);
    return Promise.reject(error);
  }
);

// 响应拦截器
apiClient.interceptors.response.use(
  (response: AxiosResponse<APIResponse>) => {
    console.log(`API Response: ${response.config.url}`, response.data);
    return response;
  },
  (error) => {
    console.error('API Response Error:', error);
    if (error.response?.data?.message) {
      throw new Error(error.response.data.message);
    }
    throw new Error(error.message || '网络请求失败');
  }
);

export class TETApiService {
  /**
   * 获取可用的时间框架
   */
  static async getTimeframes(): Promise<Timeframe[]> {
    const response = await apiClient.get<APIResponse<Timeframe[]>>('/api/timeframes');
    return response.data.data || [];
  }

  /**
   * 获取指定类型的信号榜单
   */
  static async getLeaderboard(
    signalType: SignalType,
    timeframe: Timeframe = '15m',
    limit: number = 50
  ): Promise<LeaderboardItem[]> {
    const response = await apiClient.get<APIResponse<LeaderboardItem[]>>(
      `/api/leaderboard/${signalType}`,
      {
        params: { timeframe, limit }
      }
    );
    return response.data.data || [];
  }

  /**
   * 获取波动率排行榜
   */
  static async getVolatilityRanking(limit: number = 50): Promise<VolatilityItem[]> {
    try {
      const response = await apiClient.get<APIResponse<VolatilityItem[]>>(
        '/api/volatility-ranking',
        { params: { limit } }
      );
      return response.data.data || [];
    } catch (error) {
      console.warn('Fallback: getVolatilityRanking returning [] due to error:', error);
      return [];
    }
  }

  /**
   * 获取爆仓排行榜
   */
  static async getLiquidationRanking(limit: number = 50): Promise<import('../types').LiquidationRankingItem[]> {
    const response = await apiClient.get<APIResponse<import('../types').LiquidationRankingItem[]>>(
      '/api/liquidation-ranking',
      {
        params: { limit }
      }
    );
    return response.data.data || [];
  }

  /**
   * 获取持仓量排行榜
   */
  static async getOpenInterestRanking(limit: number = 50): Promise<OpenInterestRankingItem[]> {
    try {
      const response = await apiClient.get<APIResponse<OpenInterestRankingItem[]>>(
        '/api/open-interest-ranking',
        { params: { limit } }
      );
      return response.data.data || [];
    } catch (error) {
      console.warn('Fallback: getOpenInterestRanking returning [] due to error:', error);
      return [];
    }
  }

  /**
   * 获取市场概览数据
   */
  static async getMarketOverview(timeframes: Timeframe[] = ['15m', '1h', '4h', '1d']): Promise<MarketOverview> {
    const response = await apiClient.get<APIResponse<MarketOverview>>(
      '/api/market-overview',
      {
        params: { timeframes: timeframes.join(',') }
      }
    );
    return response.data.data || { summary: {} as any, timeframes: {} };
  }

  /**
   * 清除榜单数据
   */
  static async clearLeaderboards(timeframe?: Timeframe): Promise<void> {
    await apiClient.delete('/api/leaderboard/clear', {
      params: timeframe ? { timeframe } : {}
    });
  }

  /**
   * 健康检查
   */
  static async healthCheck(): Promise<boolean> {
    try {
      const response = await apiClient.get<APIResponse>('/health');
      return response.data.success;
    } catch {
      return false;
    }
  }
}

export default TETApiService;
