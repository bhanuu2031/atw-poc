import React, { useState, useMemo } from 'react';
import ScoreBar from './ScoreBar';
import TierBadge from './TierBadge';

const ALL_TIERS = ['All', 'Platinum', 'Gold', 'Silver', 'Bronze', 'At-Risk'];

const TIER_ICON = { Platinum: '💎', Gold: '🥇', Silver: '🥈', Bronze: '🥉', 'At-Risk': '⚠️' };

export default function DealerDashboard({ dealers, loading, error, onSelectDealer, selectedId }) {
  const [activeFilter, setActiveFilter] = useState('All');
  const [sortKey, setSortKey]     = useState('composite_score');
  const [sortDir, setSortDir]     = useState('desc');

  const tierCounts = useMemo(() => {
    const counts = {};
    (dealers || []).forEach(d => {
      counts[d.tier] = (counts[d.tier] || 0) + 1;
    });
    return counts;
  }, [dealers]);

  const stats = useMemo(() => {
    if (!dealers?.length) return { total: 0, avg: 0, atRisk: 0, platinum: 0 };
    const total    = dealers.length;
    const avg      = dealers.reduce((s, d) => s + d.composite_score, 0) / total;
    const atRisk   = dealers.filter(d => d.tier === 'At-Risk').length;
    const platinum = dealers.filter(d => d.tier === 'Platinum').length;
    return { total, avg: avg.toFixed(1), atRisk, platinum };
  }, [dealers]);

  const filtered = useMemo(() => {
    let list = dealers || [];
    if (activeFilter !== 'All') list = list.filter(d => d.tier === activeFilter);
    const dir = sortDir === 'asc' ? 1 : -1;
    return [...list].sort((a, b) => {
      const av = a[sortKey] ?? '';
      const bv = b[sortKey] ?? '';
      if (typeof av === 'number') return (av - bv) * dir;
      return String(av).localeCompare(String(bv)) * dir;
    });
  }, [dealers, activeFilter, sortKey, sortDir]);

  const handleSort = (key) => {
    if (sortKey === key) setSortDir(d => d === 'asc' ? 'desc' : 'asc');
    else { setSortKey(key); setSortDir('desc'); }
  };

  const SortIcon = ({ k }) => {
    if (sortKey !== k) return <span style={{ color: 'var(--text-muted)', marginLeft: 4 }}>↕</span>;
    return <span style={{ color: 'var(--accent-solid)', marginLeft: 4 }}>{sortDir === 'asc' ? '↑' : '↓'}</span>;
  };

  if (loading) return (
    <div className="loading-screen">
      <div className="loading-spinner" />
      <span style={{ color: 'var(--text-muted)', fontSize: '0.85rem' }}>Loading dealer intelligence…</span>
    </div>
  );

  if (error) return (
    <div className="error-banner">⚠️ {error}</div>
  );

  return (
    <>
      {/* Stats Row */}
      <div className="stats-row">
        <div className="stat-card animate-fade-in-up" style={{ animationDelay: '0.05s' }}>
          <div className="stat-card-value gradient-text">{stats.total}</div>
          <div className="stat-card-label">Total Dealers</div>
        </div>
        <div className="stat-card animate-fade-in-up" style={{ animationDelay: '0.10s' }}>
          <div className="stat-card-value" style={{ color: 'var(--score-high)' }}>{stats.avg}</div>
          <div className="stat-card-label">Avg Health Score</div>
        </div>
        <div className="stat-card animate-fade-in-up" style={{ animationDelay: '0.15s' }}>
          <div className="stat-card-value" style={{ color: 'var(--tier-platinum)' }}>{stats.platinum}</div>
          <div className="stat-card-label">Platinum Dealers</div>
        </div>
        <div className="stat-card animate-fade-in-up" style={{ animationDelay: '0.20s' }}>
          <div className="stat-card-value" style={{ color: 'var(--tier-atrisk)' }}>{stats.atRisk}</div>
          <div className="stat-card-label">At-Risk Dealers</div>
        </div>
      </div>

      {/* Tier Filters */}
      <div className="tier-tabs">
        {ALL_TIERS.map(t => (
          <button
            key={t}
            className={`tier-tab${activeFilter === t ? ' active' : ''}`}
            onClick={() => setActiveFilter(t)}
            id={`tier-filter-${t.toLowerCase().replace(/\s/g, '-')}`}
          >
            {t !== 'All' && TIER_ICON[t] + ' '}
            {t}
            {t !== 'All' && tierCounts[t] !== undefined && (
              <span className="tier-tab-count">{tierCounts[t]}</span>
            )}
            {t === 'All' && (
              <span className="tier-tab-count">{dealers?.length || 0}</span>
            )}
          </button>
        ))}
      </div>

      {/* Dealer Table */}
      <div className="dealer-table-wrap">
        <table className="dealer-table">
          <thead>
            <tr>
              <th onClick={() => handleSort('dealer_name')} id="th-dealer-name">
                Dealer <SortIcon k="dealer_name" />
              </th>
              <th onClick={() => handleSort('tier')} id="th-tier">
                Tier <SortIcon k="tier" />
              </th>
              <th onClick={() => handleSort('composite_score')} id="th-score">
                Health Score <SortIcon k="composite_score" />
              </th>
              <th onClick={() => handleSort('account_manager')} id="th-am">
                Account Mgr <SortIcon k="account_manager" />
              </th>
              <th onClick={() => handleSort('region')} id="th-region">
                Region <SortIcon k="region" />
              </th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((d, i) => (
              <tr
                key={d.dealer_id}
                className={selectedId === d.dealer_id ? 'selected' : ''}
                onClick={() => onSelectDealer(d)}
                style={{ animationDelay: `${i * 0.02}s` }}
                id={`dealer-row-${d.dealer_id}`}
              >
                <td>
                  <div className="dealer-name-cell">{d.dealer_name}</div>
                  <div className="dealer-region">{d.region}</div>
                </td>
                <td>
                  <TierBadge tier={d.tier} />
                  {d.low_confidence && (
                    <div style={{ marginTop: 4 }}>
                      <span className="low-confidence-badge">⚡ Low data</span>
                    </div>
                  )}
                </td>
                <td style={{ minWidth: 140 }}>
                  <ScoreBar score={d.composite_score} />
                </td>
                <td className="dealer-am">{d.account_manager}</td>
                <td style={{ color: 'var(--text-secondary)', fontSize: '0.8rem' }}>{d.region}</td>
              </tr>
            ))}
            {filtered.length === 0 && (
              <tr>
                <td colSpan={5} style={{ textAlign: 'center', padding: '40px', color: 'var(--text-muted)' }}>
                  No dealers in this tier.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </>
  );
}
