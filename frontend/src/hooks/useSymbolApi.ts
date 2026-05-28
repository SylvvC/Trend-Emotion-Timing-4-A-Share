import { useQuery } from '@tanstack/react-query';
import axios from 'axios';
import type {
  APIResponse,
  SymbolOverview,
  PriceHistoryItem,
  SignalHistoryItem,
  EmotionHistoryItem,
  OpenInterestItem,
  LiquidationItem,
  ScanHistoryItem,
  OrderbookItem
} from '../types';

// In dev, use same-origin requests so Vite proxy can forward to the backend.
// In production, use the configured base URL.
const isDev = import.meta.env.DEV;
const API_BASE_URL = isDev ? '' : (import.meta.env.VITE_API_BASE_URL || '');

// 获取股票概览信息
export function useSymbolOverview(symbol: string, timeframe: string = 'daily') {
  return useQuery<APIResponse<SymbolOverview>>({
    queryKey: ['symbol-overview', symbol, timeframe],
    queryFn: async () => {
      const response = await axios.get(`${API_BASE_URL}/api/symbol/${encodeURIComponent(symbol)}/overview`, {
        params: { timeframe }
      });
      return response.data;
    },
    staleTime: 30000,
    select: (data) => data.data
  });
}

// 获取价格历史数据
export function useSymbolPriceHistory(symbol: string, timeframe: string = 'daily', limit: number = 100) {
  return useQuery<APIResponse<PriceHistoryItem[]>>({
    queryKey: ['symbol-price-history', symbol, timeframe, limit],
    queryFn: async () => {
      const response = await axios.get(`${API_BASE_URL}/api/symbol/${encodeURIComponent(symbol)}/price-history`, {
        params: { timeframe, limit }
      });
      return response.data;
    },
    staleTime: 30000,
    select: (data) => data.data
  });
}

// 获取信号历史数据
export function useSymbolSignalHistory(symbol: string, timeframe: string = 'daily', limit: number = 50) {
  return useQuery<APIResponse<SignalHistoryItem[]>>({
    queryKey: ['symbol-signal-history', symbol, timeframe, limit],
    queryFn: async () => {
      const response = await axios.get(`${API_BASE_URL}/api/symbol/${encodeURIComponent(symbol)}/signal-history`, {
        params: { timeframe, limit }
      });
      return response.data;
    },
    staleTime: 30000,
    select: (data) => data.data
  });
}

// 获取情绪历史数据
export function useSymbolEmotionHistory(symbol: string, timeframe: string = 'daily', limit: number = 100) {
  return useQuery<APIResponse<EmotionHistoryItem[]>>({
    queryKey: ['symbol-emotion-history', symbol, timeframe, limit],
    queryFn: async () => {
      const response = await axios.get(`${API_BASE_URL}/api/symbol/${encodeURIComponent(symbol)}/emotion-history`, {
        params: { timeframe, limit }
      });
      return response.data;
    },
    staleTime: 30000,
    select: (data) => data.data
  });
}

// 获取持仓数据（A股不适用，始终返回空数组）
export function useSymbolOpenInterest(symbol: string, limit: number = 100) {
  return useQuery<APIResponse<OpenInterestItem[]>>({
    queryKey: ['symbol-open-interest', symbol, limit],
    queryFn: async () => {
      const response = await axios.get(`${API_BASE_URL}/api/symbol/${encodeURIComponent(symbol)}/open-interest`, {
        params: { limit }
      });
      return response.data;
    },
    staleTime: 30000,
    select: (data) => data.data
  });
}

// 获取爆仓数据（A股不适用，始终返回空数组）
export function useSymbolLiquidation(symbol: string, limit: number = 100) {
  return useQuery<APIResponse<LiquidationItem[]>>({
    queryKey: ['symbol-liquidation', symbol, limit],
    queryFn: async () => {
      const response = await axios.get(`${API_BASE_URL}/api/symbol/${encodeURIComponent(symbol)}/liquidation`, {
        params: { limit }
      });
      return response.data;
    },
    staleTime: 30000,
    select: (data) => data.data
  });
}

// 获取扫描历史数据
export function useSymbolScanHistory(symbol: string, timeframe: string = 'daily', limit: number = 50) {
  return useQuery<APIResponse<ScanHistoryItem[]>>({
    queryKey: ['symbol-scan-history', symbol, timeframe, limit],
    queryFn: async () => {
      const response = await axios.get(`${API_BASE_URL}/api/symbol/${encodeURIComponent(symbol)}/scan-history`, {
        params: { timeframe, limit }
      });
      return response.data;
    },
    staleTime: 30000,
    select: (data) => data.data
  });
}

// 获取订单簿数据（A股不适用，始终返回空数组）
export function useSymbolOrderbook(symbol: string, limit: number = 50) {
  return useQuery<APIResponse<OrderbookItem[]>>({
    queryKey: ['symbol-orderbook', symbol, limit],
    queryFn: async () => {
      const response = await axios.get(`${API_BASE_URL}/api/symbol/${encodeURIComponent(symbol)}/orderbook`, {
        params: { limit }
      });
      return response.data;
    },
    staleTime: 30000,
    select: (data) => data.data
  });
}

// 获取时机指标历史数据（基于信号历史数据）
export function useSymbolTimingHistory(symbol: string, timeframe: string = 'daily', limit: number = 100) {
  return useQuery<APIResponse<{ timestamp: string; timing_indicator: number }[]>>({
    queryKey: ['symbol-timing-history', symbol, timeframe, limit],
    queryFn: async () => {
      const response = await axios.get(`${API_BASE_URL}/api/symbol/${encodeURIComponent(symbol)}/signal-history`, {
        params: { timeframe, limit }
      });
      return response.data;
    },
    staleTime: 30000,
    select: (data) => {
      if (!data.data || !Array.isArray(data.data)) return [];
      return data.data.map((item: any) => ({
        timestamp: item.timestamp,
        timing_indicator: item.timing_indicator || 0
      }));
    }
  });
}