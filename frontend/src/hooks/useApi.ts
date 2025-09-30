import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { TETApiService } from '../services/api';
import type { SignalType, Timeframe } from '../types';

// Query Keys
export const queryKeys = {
  timeframes: ['timeframes'] as const,
  leaderboard: (type: SignalType, timeframe: Timeframe) => ['leaderboard', type, timeframe] as const,
  volatilityRanking: (limit: number) => ['volatilityRanking', limit] as const,
  liquidationRanking: (limit: number) => ['liquidationRanking', limit] as const,
  openInterestRanking: (limit: number) => ['openInterestRanking', limit] as const,
  marketOverview: (timeframes: Timeframe[]) => ['marketOverview', timeframes] as const,
  health: ['health'] as const,
};

// Timeframes Query
export function useTimeframes() {
  return useQuery({
    queryKey: queryKeys.timeframes,
    queryFn: TETApiService.getTimeframes,
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
}

// Leaderboard Query
export function useLeaderboard(signalType: SignalType, timeframe: Timeframe, limit: number = 50) {
  return useQuery({
    queryKey: queryKeys.leaderboard(signalType, timeframe),
    queryFn: () => TETApiService.getLeaderboard(signalType, timeframe, limit),
    staleTime: 30 * 1000, // 30 seconds
    refetchInterval: 60 * 1000, // 1 minute
  });
}

// Volatility Ranking Query
export function useVolatilityRanking(limit: number = 50) {
  return useQuery({
    queryKey: queryKeys.volatilityRanking(limit),
    queryFn: () => TETApiService.getVolatilityRanking(limit),
    staleTime: 30 * 1000, // 30 seconds
    refetchInterval: 60 * 1000, // 1 minute
  });
}

// Liquidation Ranking Query
export function useLiquidationRanking(limit: number = 50) {
  return useQuery({
    queryKey: queryKeys.liquidationRanking(limit),
    queryFn: () => TETApiService.getLiquidationRanking(limit),
    staleTime: 30 * 1000, // 30 seconds
    refetchInterval: 60 * 1000, // 1 minute
  });
}

// Open Interest Ranking Query
export function useOpenInterestRanking(limit: number = 50) {
  return useQuery({
    queryKey: queryKeys.openInterestRanking(limit),
    queryFn: () => TETApiService.getOpenInterestRanking(limit),
    staleTime: 30 * 1000, // 30 seconds
    refetchInterval: 60 * 1000, // 1 minute
  });
}

// Market Overview Query
export function useMarketOverview(timeframes: Timeframe[] = ['15m', '30m', '1h', '2h', '4h', '1d']) {
  return useQuery({
    queryKey: queryKeys.marketOverview(timeframes),
    queryFn: () => TETApiService.getMarketOverview(timeframes),
    staleTime: 30 * 1000, // 30 seconds
    refetchInterval: 60 * 1000, // 1 minute
  });
}

// Health Check Query
export function useHealthCheck() {
  return useQuery({
    queryKey: queryKeys.health,
    queryFn: TETApiService.healthCheck,
    staleTime: 30 * 1000, // 30 seconds
    refetchInterval: 30 * 1000, // 30 seconds
    retry: 3,
  });
}

// Clear Leaderboards Mutation
export function useClearLeaderboards() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (timeframe?: Timeframe) => TETApiService.clearLeaderboards(timeframe),
    onSuccess: () => {
      // 清除相关的查询缓存
      queryClient.invalidateQueries({ queryKey: ['leaderboard'] });
      queryClient.invalidateQueries({ queryKey: queryKeys.marketOverview(['15m', '30m', '1h', '2h', '4h', '1d']) });
    },
  });
}
