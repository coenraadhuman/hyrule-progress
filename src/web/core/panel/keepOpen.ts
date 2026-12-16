// The Quests and Outfits tabs' groups open or close as the player last left them, kept between visits.
import type { Signal } from '@preact/signals';

export function keepOpen(kept: Signal<Record<string, boolean>>, name: string): (e: Event) => void {
  return (e) => {
    kept.value = { ...kept.value, [name]: (e.currentTarget as HTMLDetailsElement).open };
  };
}
