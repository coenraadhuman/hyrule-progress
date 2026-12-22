import { followPointer } from '../core/layout.ts';

const screenWith = (matches: boolean) => ({ matches, addEventListener: (): void => {} });

export const useFinger = (): void => followPointer(screenWith(true));
export const useMouse = (): void => followPointer(screenWith(false));
