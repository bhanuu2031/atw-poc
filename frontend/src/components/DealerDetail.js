import React from 'react';
import {
  RadarChart,
  Radar,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  ResponsiveContainer,
  Tooltip,
} from 'recharts';
import ScoreBar from './ScoreBar';
import TierBadge from './TierBadge';

const DIMENSION_LABELS = {
  growth_volume:  'Growth & Volume',
  payment_health: 'Payment Health',
  engagement:     'Engagement',
  product_mix:    'Product Mix',
  risk_flags:     'Risk Flags',
};

const DIMENSION_ICONS = {
  growth_volume:  '📈',
  payment_health: '💳',
  engagement:     '🤝',
  product_mix:    '🗂️',
  risk_flags:     '🚩',
};

const RISK_FLAG_LABELS = {
  high_dso:          'High DSO',
  volume_drop:       'Volume Drop >50%',
  credit_utilisation:'Credit Utilisation >80%',
  low_contact:       'Low Contact Frequency',
};

const CustomRadarTooltip = ({ active, payload }) => {
  if (!active || !payload?.length) return null;
  const { subject, value } = payload[0].payload;
  return (
    <div style={{
      background: '#1a2540',
      border: '1px solid rgba(99,102,241,0.3)',
      borderRadius: 8,
      padding: '8px 12px',
      fontSize: '0.8rem',
      color: '#f1f5f9',
    }}>
      <strong>{subject}</strong><br />
      Score: <span style={{ color: '#6366f1' }}>{value}</span>
    </div>
  );
};

export default function DealerDetail({ dealer, onBack }) {
  if (!dealer) return null;

  const { dimensions = {}, risk_flags = [], low_confidence } = dealer;

  // Build radar data
  const radarData = Object.entries(dimensions).map(([key, val]) => ({
    subject:  DIMENSION_LABELS[key] || key,
    value:    val.score,
    fullMark: 100,
  }));

  const getScoreColor = (v) => {
    if (v >= 80) return 'var(--score-high)';
    if (v >= 50) return 'var(--score-mid)';
    return 'var(--score-low)';
  };

  return (
    <div className="detail-panel">
      {/* Header */}
      <div className="detail-header">
        <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
          <button className="back-btn" onClick={onBack} id="detail-back-btn">
            ← Back to Dashboard
          </button>
          <div className="detail-header-info">
            <h2>{dealer.dealer_name}</h2>
            <div className="detail-header-meta">
              <span>📍 {dealer.region}</span>
              <span>·</span>
              <span>👤 {dealer.account_manager}</span>
              <span>·</span>
              <span style={{ color: 'var(--text-muted)', fontSize: '0.72rem' }}>{dealer.dealer_id}</span>
            </div>
            <div style={{ marginTop: 8, display: 'flex', alignItems: 'center', gap: 8 }}>
              <TierBadge tier={dealer.tier} />
              {low_confidence && (
                <span className="low-confidence-badge">⚡ Low confidence — fewer than 3 orders</span>
              )}
            </div>
          </div>
        </div>

        <div className="detail-score-hero" id={`detail-score-${dealer.dealer_id}`}>
          <div
            className="detail-score-num"
            style={{ background: `linear-gradient(135deg, ${getScoreColor(dealer.composite_score)}, ${getScoreColor(dealer.composite_score)}88)` }}
          >
            {dealer.composite_score}
          </div>
          <div className="detail-score-label">Health Score</div>
        </div>
      </div>

      {/* Body */}
      <div className="detail-body">

        {/* Risk Flags */}
        {risk_flags.length > 0 && (
          <div>
            <div className="detail-chart-title" style={{ marginBottom: 8 }}>⚠️ Active Risk Flags</div>
            <div className="risk-flags-section">
              {risk_flags.map(flag => (
                <span key={flag} className="risk-chip">
                  🚩 {RISK_FLAG_LABELS[flag] || flag}
                </span>
              ))}
            </div>
          </div>
        )}

        {/* Radar Chart */}
        <div className="detail-chart-wrap">
          <div className="detail-chart-title">Dimension Radar</div>
          <ResponsiveContainer width="100%" height={220}>
            <RadarChart data={radarData} margin={{ top: 10, right: 30, bottom: 10, left: 30 }}>
              <PolarGrid stroke="rgba(255,255,255,0.06)" />
              <PolarAngleAxis
                dataKey="subject"
                tick={{ fill: '#94a3b8', fontSize: 11, fontFamily: 'Inter' }}
              />
              <PolarRadiusAxis
                angle={30}
                domain={[0, 100]}
                tick={{ fill: '#475569', fontSize: 10 }}
                tickCount={4}
              />
              <Radar
                name="Score"
                dataKey="value"
                stroke="#6366f1"
                fill="#6366f1"
                fillOpacity={0.18}
                strokeWidth={2}
              />
              <Tooltip content={<CustomRadarTooltip />} />
            </RadarChart>
          </ResponsiveContainer>
        </div>

        {/* Dimension Breakdown */}
        <div>
          <div className="detail-chart-title">Score Breakdown</div>
          <div className="dimension-grid">
            {Object.entries(dimensions).map(([key, val]) => (
              <div className="dimension-card" key={key} id={`dim-card-${key}`}>
                <div className="dimension-name">
                  <span>{DIMENSION_ICONS[key]} {DIMENSION_LABELS[key]}</span>
                  <span style={{ color: 'var(--text-muted)', fontSize: '0.7rem' }}>
                    {(val.weight * 100).toFixed(0)}% weight
                  </span>
                </div>
                <div
                  className="dimension-score-val"
                  style={{ color: getScoreColor(val.score) }}
                >
                  {val.score}
                  <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)', fontWeight: 400, marginLeft: 4 }}>
                    / 100
                  </span>
                </div>
                <ScoreBar score={val.score} showValue={false} height={4} />
                <div className="dimension-explanation" style={{ marginTop: 8 }}>
                  {val.explanation}
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Weighted contribution bar */}
        <div className="detail-chart-wrap">
          <div className="detail-chart-title">Weighted Contributions → {dealer.composite_score} total</div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 10, marginTop: 4 }}>
            {Object.entries(dimensions).map(([key, val]) => (
              <div key={key} style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                <div style={{ width: 120, fontSize: '0.76rem', color: 'var(--text-secondary)', flexShrink: 0 }}>
                  {DIMENSION_ICONS[key]} {DIMENSION_LABELS[key]}
                </div>
                <div style={{ flex: 1 }}>
                  <ScoreBar score={val.weighted} showValue={false} height={5} />
                </div>
                <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)', minWidth: 38, textAlign: 'right' }}>
                  +{val.weighted.toFixed(1)}
                </div>
              </div>
            ))}
          </div>
        </div>

      </div>
    </div>
  );
}
