import React, { useState, useEffect, useCallback } from 'react';
import axios from 'axios';
import './App.css';

import DealerDashboard from './components/DealerDashboard';
import DealerDetail    from './components/DealerDetail';
import ChatInterface   from './components/ChatInterface';

const API = 'http://localhost:8000';

export default function App() {
  const [dealers, setDealers]               = useState([]);
  const [loading, setLoading]               = useState(true);
  const [error, setError]                   = useState(null);
  const [selectedDealer, setSelectedDealer] = useState(null);
  const [isRefreshing, setIsRefreshing]     = useState(false);
  const [chatTrigger, setChatTrigger]       = useState(null);
  const [dataSource, setDataSource]         = useState('');

  const fetchDealers = useCallback(async () => {
    try {
      setError(null);
      const res = await axios.get(`${API}/api/dealers`);
      setDealers(res.data.dealers);
      setDataSource(res.data.source);
    } catch (err) {
      setError('Cannot connect to backend. Make sure the FastAPI server is running on port 8000.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { fetchDealers(); }, [fetchDealers]);

  const handleRefresh = async () => {
    setIsRefreshing(true);
    try {
      await axios.post(`${API}/api/scores/refresh`);
      await fetchDealers();
    } catch (err) {
      setError('Failed to refresh scores.');
    } finally {
      setIsRefreshing(false);
    }
  };

  const handleSelectDealer = (dealer) => {
    setSelectedDealer(dealer);
    // Trigger chat to ask about this dealer
    setChatTrigger({ ...dealer, _t: Date.now() });
  };

  const handleCloseDetail = () => {
    setSelectedDealer(null);
  };

  // ── Theme toggle ────────────────────────────────────────────
  const [isLight, setIsLight] = useState(() => {
    return localStorage.getItem('dia-theme') === 'light';
  });

  useEffect(() => {
    if (isLight) {
      document.body.classList.add('light');
      localStorage.setItem('dia-theme', 'light');
    } else {
      document.body.classList.remove('light');
      localStorage.setItem('dia-theme', 'dark');
    }
  }, [isLight]);

  const toggleTheme = () => setIsLight(prev => !prev);
  // ────────────────────────────────────────────────────────────

  return (
    <div className="app-shell">
      {/* Top Navigation */}
      <nav className="top-nav" role="navigation">
        <div className="nav-brand">
          <div className="nav-brand-icon">📊</div>
          <div>
            <div className="nav-brand-text">Dealer Intelligence</div>
            <div className="nav-brand-sub">Phase 0 POC · {dataSource === 'cache' ? 'Cached' : 'Live'} data</div>
          </div>
        </div>

        <div className="nav-status">
          <div className="nav-status-dot" />
          Powered by Groq · USE_DUMMY_DATA=true
        </div>

        <div className="nav-actions">
          {/* Theme toggle */}
          <button
            id="theme-toggle-btn"
            className="theme-toggle"
            onClick={toggleTheme}
            title={isLight ? 'Switch to Dark Mode' : 'Switch to Light Mode'}
            aria-label="Toggle theme"
          >
            {isLight ? '🌙' : '☀️'}
          </button>

          <button
            id="refresh-scores-btn"
            className="btn-ghost"
            onClick={handleRefresh}
            disabled={isRefreshing || loading}
            title="Recompute all scores"
          >
            {isRefreshing ? '⟳ Refreshing…' : '↻ Refresh Scores'}
          </button>
        </div>
      </nav>

      {/* Error Banner */}
      {error && (
        <div className="error-banner" role="alert">
          ⚠️ {error}
        </div>
      )}

      {/* Main Panels */}
      <div className="panels">
        {/* Left Panel — Dashboard */}
        <section className="panel-left" aria-label="Dealer Dashboard">
          <div className="panel-header">
            <div className="panel-title">
              <div className="panel-title-icon">🏢</div>
              Dealer Portfolio
            </div>
            <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
              {dealers.length} dealers · Click a row for detail
            </span>
          </div>

          <DealerDashboard
            dealers={dealers}
            loading={loading}
            error={null}
            onSelectDealer={handleSelectDealer}
            selectedId={selectedDealer?.dealer_id}
          />

          {/* Dealer Detail Overlay */}
          {selectedDealer && (
            <DealerDetail
              dealer={selectedDealer}
              onBack={handleCloseDetail}
            />
          )}
        </section>

        {/* Right Panel — Chat */}
        <section className="panel-right" aria-label="AI Chat Agent">
          <div className="panel-header">
            <div className="panel-title">
              <div className="panel-title-icon">🤖</div>
              AI Chat Agent
            </div>
            <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
              llama-3.3-70b via Groq
            </span>
          </div>

          <ChatInterface selectedDealer={chatTrigger} />
        </section>
      </div>
    </div>
  );
}
