import type { DeltaInfo, DeltaInfoInt } from '../types';
import { getDeltaDisplay } from '../utils/format';

interface DeltaCellProps {
  delta: DeltaInfo | DeltaInfoInt;
  isCurrency?: boolean;
  showDetails?: boolean;
}

export default function DeltaCell({
  delta,
  isCurrency = false,
  showDetails = true,
}: DeltaCellProps) {
  const display = getDeltaDisplay(delta, isCurrency);

  return (
    <div className="flex flex-col">
      <span className="font-medium text-surface-100">{display.currentFormatted}</span>
      {showDetails && display.hasChange && (
        <span className={`text-xs ${display.className}`}>
          {display.changeFormatted} ({display.percentageFormatted})
        </span>
      )}
      {showDetails && !display.hasChange && (
        <span className="text-xs text-surface-500">No prior data</span>
      )}
    </div>
  );
}
