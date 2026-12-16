// Your own marker's badge, as on the map (map/mine.ts draws the same on a canvas): legend, lists, the editor.
import { fillOf, inkOf, MARKER_ICONS } from '../mine.ts';

const GLYPH_SIZE = 19;

function Glyph({ icon, ink }: { icon: string; ink: string }) {
  const path = MARKER_ICONS[icon];
  if (path) return <path d={path} fill={ink} transform="translate(4.8 4.8) scale(.7)" />;
  return <text x="16" y="17" text-anchor="middle" dominant-baseline="central" font-size={GLYPH_SIZE} font-weight="800" fill={ink} font-family="system-ui, sans-serif">?</text>;
}

export function MineBadge({ color, icon, size = 22 }: { color: string; icon: string; size?: number }) {
  return (
    <svg class="mine-badge" viewBox="0 0 32 32" width={size} height={size} aria-hidden="true">
      <circle cx="16" cy="16" r="14.5" fill={fillOf(color)} stroke="#141414" stroke-width="1.5" />
      <Glyph icon={icon} ink={inkOf(color)} />
    </svg>
  );
}
