// Over the map, at the top: a button per map layer (for a game with more than one), the Play chip and Link.
import { commands } from '../commands.ts';
import { REMOTE } from '../env.ts';
import { GAME } from '../game.ts';
import { layerName, t } from '../i18n.ts';
import { iconSrc } from '../icons.ts';
import { follow, gameChip, live, liveOn, playerPos, playGame } from '../live.ts';
import { layer } from '../state.ts';
import { toast } from '../toast.ts';

function chipClick(): void {
  const chip = gameChip.value;
  if (chip === 'live' && !follow.value) commands.focusLink();
  else if (chip === 'open') toast(t('game.chipTitle.open'));
  else if (chip === 'play') void playGame();
}

function PlayChip() {
  if (REMOTE || !GAME.live) return null;
  const chip = gameChip.value;
  return (
    <button type="button" id="play-game" class="play-game" data-state={chip} disabled={chip === 'starting'} title={t(`game.chipTitle.${chip}`)} onClick={chipClick}>
      <span>{t(`game.chip.${chip}`)}</span>
    </button>
  );
}

function FindLink() {
  if (!playerPos.value) return null;
  const title = follow.value ? 'link.following' : live.value && liveOn.value ? 'link.titleLive' : 'link.title';
  return (
    <button type="button" id="find-link" class={`find-link${follow.value ? ' on' : ''}`} title={t(title)} onClick={() => commands.focusLink()}>
      <img src={iconSrc('player')} alt="" /><span>{t('link')}</span>
    </button>
  );
}

function LayerButton({ name }: { name: string }) {
  return (
    <button type="button" data-layer={name} class={layer.value === name ? 'on' : undefined} onClick={() => { layer.value = name; }}>
      <img src={iconSrc(name)} alt="" /><span>{layerName(name)}</span>
    </button>
  );
}

export function MapButtons() {
  const layers = GAME.layers.length > 1 ? GAME.layers : [];
  return (
    <nav class="layers" id="layers">
      {layers.map((l) => <LayerButton key={l} name={l} />)}
      <PlayChip />
      <FindLink />
    </nav>
  );
}
