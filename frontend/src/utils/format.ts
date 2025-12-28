import type { DeltaInfo, DeltaInfoInt } from '../types';

/**
 * Format a number as currency (USD)
 */
export function formatCurrency(value: number): string {
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    notation: value >= 1_000_000 ? 'compact' : 'standard',
    maximumFractionDigits: value >= 1_000_000 ? 1 : 0,
  }).format(value);
}

/**
 * Format a large number with compact notation
 */
export function formatNumber(value: number): string {
  return new Intl.NumberFormat('en-US', {
    notation: value >= 10_000 ? 'compact' : 'standard',
    maximumFractionDigits: value >= 10_000 ? 1 : 0,
  }).format(value);
}

/**
 * Format percentage change with sign
 */
export function formatPercentage(value: number | null): string {
  if (value === null) return 'N/A';
  const sign = value > 0 ? '+' : '';
  return `${sign}${value.toFixed(1)}%`;
}

/**
 * Format absolute change with sign
 */
export function formatAbsoluteChange(value: number | null, isCurrency: boolean = false): string {
  if (value === null) return 'N/A';
  const sign = value > 0 ? '+' : '';
  if (isCurrency) {
    return `${sign}${formatCurrency(value)}`;
  }
  return `${sign}${formatNumber(value)}`;
}

/**
 * Get delta display info including formatted values and CSS class
 */
export function getDeltaDisplay(
  delta: DeltaInfo | DeltaInfoInt,
  isCurrency: boolean = false
): {
  currentFormatted: string;
  changeFormatted: string;
  percentageFormatted: string;
  className: string;
  hasChange: boolean;
} {
  const currentFormatted = isCurrency
    ? formatCurrency(delta.current_value)
    : formatNumber(delta.current_value);

  const hasChange = delta.percentage_change !== null && delta.absolute_change !== null;

  let className = 'delta-neutral';
  if (hasChange) {
    if (delta.percentage_change! > 0) {
      className = 'delta-positive';
    } else if (delta.percentage_change! < 0) {
      className = 'delta-negative';
    }
  }

  return {
    currentFormatted,
    changeFormatted: formatAbsoluteChange(delta.absolute_change, isCurrency),
    percentageFormatted: formatPercentage(delta.percentage_change),
    className,
    hasChange,
  };
}

/**
 * Truncate text to a maximum length
 */
export function truncateText(text: string | null, maxLength: number = 100): string {
  if (!text) return '';
  if (text.length <= maxLength) return text;
  return text.slice(0, maxLength).trim() + '...';
}

/**
 * Format EIN number with dashes (XX-XXXXXXX)
 */
export function formatEIN(ein: string): string {
  if (ein.length !== 9) return ein;
  return `${ein.slice(0, 2)}-${ein.slice(2)}`;
}
