import { create } from 'zustand';
import type { AppStore, Timeframe, SignalType, RefreshSettings } from '../types';

const DEFAULT_REFRESH_SETTINGS: RefreshSettings = {
  enabled: true,
  interval: 30,
  countdown: 30,
};

export const useAppStore = create<AppStore>()((set, get) => ({
  timeframeBySignal: {
    buy: (localStorage.getItem('activeBuyTimeframe') as Timeframe) || 'daily',
    sell: (localStorage.getItem('activeSellTimeframe') as Timeframe) || 'daily',
    all: (localStorage.getItem('activeAllTimeframe') as Timeframe) || 'daily',
  },
  selectedSignalType: 'all',
  refreshSettings: DEFAULT_REFRESH_SETTINGS,

  setSignalTimeframe: (type: SignalType, timeframe: Timeframe) => {
    set((state) => ({
      timeframeBySignal: {
        ...state.timeframeBySignal,
        [type]: timeframe,
      },
    }));
    localStorage.setItem(`active${type.charAt(0).toUpperCase() + type.slice(1)}Timeframe`, timeframe);
  },

  setSelectedSignalType: (type: SignalType) => {
    set({ selectedSignalType: type });
  },

  setRefreshSettings: (settings: Partial<RefreshSettings>) => {
    set((state) => ({
      refreshSettings: {
        ...state.refreshSettings,
        ...settings,
      },
    }));
  },

  toggleRefresh: () => {
    set((state) => ({
      refreshSettings: {
        ...state.refreshSettings,
        enabled: !state.refreshSettings.enabled,
        countdown: state.refreshSettings.enabled ? 0 : state.refreshSettings.interval,
      },
    }));
  },

  updateCountdown: (countdown: number) => {
    set((state) => ({
      refreshSettings: {
        ...state.refreshSettings,
        countdown,
      },
    }));
  },
}));
