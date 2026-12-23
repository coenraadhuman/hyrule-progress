// A finger held still on the map: what a right-click is with a mouse (iOS sends no contextmenu for it).
const HOLD_MS = 500;
const SLOP_PX = 10;

export type Schedule = (run: () => void, ms: number) => () => void;
interface Finger { pointerType: string; clientX: number; clientY: number }

export function later(run: () => void, ms: number): () => void {
  const id = setTimeout(run, ms);
  return () => clearTimeout(id);
}

export class LongPress {
  private start: Finger | null = null;
  private callOff: (() => void) | null = null;
  private held = false;

  constructor(private readonly onHold: (x: number, y: number) => void, private readonly schedule: Schedule) {}

  down(f: Finger): void {
    this.held = false;
    if (this.start) this.stop();
    else if (f.pointerType !== 'mouse') this.begin(f);
  }

  move(f: Finger): void {
    if (this.start && Math.hypot(f.clientX - this.start.clientX, f.clientY - this.start.clientY) > SLOP_PX) this.stop();
  }

  up(): void {
    this.stop();
  }

  forget(): void {
    this.held = false;
    this.stop();
  }

  wasHeld(): boolean {
    return this.held;
  }

  /** a finger down or just held: Android's own long-press menu is this same press */
  touching(): boolean {
    return this.start !== null || this.held;
  }

  private begin(f: Finger): void {
    this.start = f;
    this.callOff = this.schedule(() => this.hold(f), HOLD_MS);
  }

  private hold(f: Finger): void {
    this.start = null;
    this.callOff = null;
    this.held = true;
    this.onHold(f.clientX, f.clientY);
  }

  private stop(): void {
    this.callOff?.();
    this.callOff = null;
    this.start = null;
  }
}
