import React from 'react';

const TIER_ICONS = {
  Platinum: '💎',
  Gold:     '🥇',
  Silver:   '🥈',
  Bronze:   '🥉',
  'At-Risk':'⚠️',
};

const tierClass = (tier) =>
  tier === 'At-Risk'
    ? 'tier-badge tier-badge--at-risk'
    : `tier-badge tier-badge--${tier.toLowerCase()}`;

export default function TierBadge({ tier, showIcon = true }) {
  if (!tier) return null;
  return (
    <span className={tierClass(tier)}>
      {showIcon && <span>{TIER_ICONS[tier] || ''}</span>}
      {tier}
    </span>
  );
}
