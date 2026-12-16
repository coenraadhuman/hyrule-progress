// Your own marker's badge, as on the map (map/mine.ts draws the same on a canvas): legend, lists, the editor.
import { fillOf, inkOf, MARKER_ICONS } from '../mine.ts';

const GLYPH_SIZE = 19;
export function MineBadge({ color, icon, size = 22 }: { color: string; icon: string; size?: number }) {
  const ink = inkOf(color);
  const path = MARKER_ICONS[icon];
  return (
    <svg class="mine-badge" viewBox="0 0 32 32" width={size} height={size} aria-hidden="true">
      <circle cx="16" cy="16" r="14.5" fill={fillOf(color)} stroke="#141414" stroke-width="1.5" />
      {path ? (
        <path d={path} fill={ink} transform="translate(4.8 4.8) scale(.7)" />
      ) : (
        <text x="16" y="17" text-anchor="middle" dominant-baseline="central" font-size={GLYPH_SIZE} font-weight="800" fill={ink} font-family="system-ui, sans-serif">?</text>
      )}
    </svg>
  );
}
