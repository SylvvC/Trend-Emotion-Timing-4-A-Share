import { create } from 'zustand';
import type { AppStore, Timeframe, SignalType } from '../types';

export const useAppStore = create<AppStore>()((set, get) => ({
  timeframeBySignal: {
    buy: (localStorage.getItem('activeBuyTimeframe') as Timeframe) || '15m',
    sell: (localStorage.getItem('activeSellTimeframe') as Timeframe) || '15m',
    all: (localStorage.getItem('activeAllTimeframe') as Timeframe) || '15m',
  },
  selectedSignalType: 'all',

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
}));
