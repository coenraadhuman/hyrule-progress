import { useEffect, useRef } from 'preact/hooks';
import { firstRun, setupOpen } from './setup.ts';

export const closeSettings = (): void => {
  setupOpen.value = false;
};

const settingsShown = () => setupOpen.value && !firstRun.value;

export function useEscapeClosesSettings(): void {
  useEffect(() => {
    const esc = (e: KeyboardEvent) => { if (e.key === 'Escape' && settingsShown()) closeSettings(); };
    addEventListener('keydown', esc);
    return () => removeEventListener('keydown', esc);
  }, []);
}

// pressed outside too: a press inside let go outside, as when selecting a path, is no click outside
export function useOutsideClickCloses() {
  const pressedOutside = useRef(false);
  return {
    onMouseDown: (e: MouseEvent) => { pressedOutside.current = e.target === e.currentTarget; },
    onClick: (e: MouseEvent) => { if (pressedOutside.current && e.target === e.currentTarget && settingsShown()) closeSettings(); },
  };
}
