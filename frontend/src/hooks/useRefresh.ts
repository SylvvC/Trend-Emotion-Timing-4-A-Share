import { useEffect, useRef } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { useAppStore } from '../stores/useAppStore';

export function useAutoRefresh() {
  const queryClient = useQueryClient();
  const { refreshSettings, updateCountdown, toggleRefresh } = useAppStore();
  const intervalRef = useRef<NodeJS.Timeout | null>(null);
  const countdownRef = useRef<NodeJS.Timeout | null>(null);

  const startCountdown = () => {
    if (!refreshSettings.enabled) return;

    let countdown = refreshSettings.interval;
    updateCountdown(countdown);

    countdownRef.current = setInterval(() => {
      countdown -= 1;
      updateCountdown(countdown);

      if (countdown <= 0) {
        // 刷新所有数据
        queryClient.invalidateQueries();
        countdown = refreshSettings.interval;
        updateCountdown(countdown);
      }
    }, 1000);
  };

  const stopCountdown = () => {
    if (countdownRef.current) {
      clearInterval(countdownRef.current);
      countdownRef.current = null;
    }
  };

  useEffect(() => {
    if (refreshSettings.enabled) {
      startCountdown();
    } else {
      stopCountdown();
    }

    return () => {
      stopCountdown();
    };
  }, [refreshSettings.enabled, refreshSettings.interval]);

  // 页面可见性变化处理
  useEffect(() => {
    const handleVisibilityChange = () => {
      if (document.hidden) {
        stopCountdown();
      } else if (refreshSettings.enabled) {
        startCountdown();
      }
    };

    document.addEventListener('visibilitychange', handleVisibilityChange);
    return () => {
      document.removeEventListener('visibilitychange', handleVisibilityChange);
    };
  }, [refreshSettings.enabled, refreshSettings.interval]);

  const manualRefresh = () => {
    queryClient.invalidateQueries();
    if (refreshSettings.enabled) {
      stopCountdown();
      startCountdown();
    }
  };

  return {
    manualRefresh,
    isEnabled: refreshSettings.enabled,
    countdown: refreshSettings.countdown,
    toggle: toggleRefresh,
  };
}