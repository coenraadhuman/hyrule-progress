// Under the title: the game shown, and a button that shows the other one. Only on this PC: the game shown is the
// app's, so another device (the phone view) can't switch it for everyone.
import { REMOTE } from '../env.ts';
import { type GameChoice, games, showGame } from '../games.ts';
import { t } from '../i18n.ts';

function SwitchTo({ other }: { other: GameChoice }) {
  const label = t('games.switchTo', { name: other.name });
  return (
    <button type="button" id="game-switch" class="game-switch" title={label} aria-label={label} onClick={() => void showGame(other.id)}>
      <span aria-hidden="true">⇄</span> {other.name}
    </button>
  );
}

export function GameLine({ canSwitch = !REMOTE }: { canSwitch?: boolean }) {
  const shown = games.value.find((g) => g.shown);
  if (!shown) return null;
  const other = games.value.find((g) => !g.shown);
  return (
    <div class="game-line">
      <span id="game-name" class="game-name">{shown.name}</span>
      {canSwitch && other && <SwitchTo other={other} />}
    </div>
  );
}
