// A marker's picture (a boss's, a chest's contents': core/pictures.ts) on the left of its popup or its row in a stacked
// list; the text keeps its size beside it, and the picture fills the text's height (style.css).
import type { ComponentChildren } from 'preact';

export function WithPicture({ src, children }: { src: string | null | undefined; children?: ComponentChildren }) {
  if (!src) return <>{children}</>;
  return (
    <div class="pictured">
      <div class="pictured-pic"><img src={src} alt="" /></div>
      <div class="pictured-text">{children}</div>
    </div>
  );
}
