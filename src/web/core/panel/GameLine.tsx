// Under the title: the game shown, and a button that shows the other one. On another device (the phone view) it shows
// it on that device only (games.ts), and only once it is set up: setting a game up is for this PC.
import { REMOTE } from '../env.ts';
import { type GameChoice, games, showGame } from '../games.ts';
import { t } from '../i18n.ts';

function SwitchTo({ other, remote }: { other: GameChoice; remote: boolean }) {
  const label = t('games.switchTo', { name: other.name });
  return (
    <button type="button" id="game-switch" class="game-switch" title={label} aria-label={label} onClick={() => void showGame(other.id, remote)}>
      <span aria-hidden="true">⇄</span> {other.name}
    </button>
  );
}

export function GameLine({ remote = REMOTE }: { remote?: boolean }) {
  const shown = games.value.find((g) => g.shown);
  if (!shown) return null;
  const other = games.value.find((g) => !g.shown && (g.set_up || !remote));
  return (
    <div class="game-line">
      <span id="game-name" class="game-name">{shown.name}</span>
      {other && <SwitchTo other={other} remote={remote} />}
    </div>
  );
}
