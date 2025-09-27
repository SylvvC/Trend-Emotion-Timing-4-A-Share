import React from 'react';
import { Routes, Route } from 'react-router-dom';
import { MainLayout } from './components/Layout/MainLayout';
import HomePage from './pages/HomePage';
import SymbolDetailPage from './pages/SymbolDetailPage';
import LeaderboardPage from './pages/LeaderboardPage';
import MarketStatusPage from './pages/MarketStatusPage';

function App() {
  return (
    <MainLayout>
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/symbol/:symbol" element={<SymbolDetailPage />} />
        <Route path="/leaderboard" element={<LeaderboardPage />} />
        <Route path="/market-status" element={<MarketStatusPage />} />
      </Routes>
    </MainLayout>
  );
}

export default App;
