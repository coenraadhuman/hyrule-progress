// Step 2: where the map data is kept, the job building it, and Rebuild.
import { esc } from '../format.ts';
import { t, tMsg } from '../i18n.ts';
import { Html } from '../ui/Html.tsx';
import { current, firstRun, info, job, rebuild, setupError } from './setup.ts';

function jobWords(): string {
  const j = job.value;
  if (!j) return '';
  if (j.done && !j.error) return j.warning ? t('setup.readyWarn', { warning: tMsg(j.warning) }) : t('setup.ready');
  return tMsg(j.message ?? '');
}

export function DataStep() {
  const st = info.value;
  const dir = `<code id="data-dir">${esc(st?.data_dir ?? '')}</code>${st?.portable ? ` ${esc(t('setup.portable'))}` : ''}`;
  const j = job.value;
  return (
    <div class="setup-step">
      <h3>{t('setup.step2')}</h3>
      <Html tag="p" class="muted" k="setup.dataNote" vars={{ dir }} />
      {j && (
        <div id="job" class="job">
          <div class="bar"><i id="job-bar" style={{ width: `${Math.round(j.progress * 100)}%` }} /></div>
          <div id="job-msg" class="muted">{jobWords()}</div>
        </div>
      )}
      {setupError.value && <div id="setup-error" class="err">{setupError.value}</div>}
      {!firstRun.value && current() && (
        <div id="rebuild-row">
          <div class="row-btns"><button type="button" id="rebuild" class="btn" disabled={!!j?.running} onClick={rebuild}>{t('setup.rebuild')}</button></div>
          <Html tag="p" class="muted small" k="setup.rebuildHint" />
        </div>
      )}
    </div>
  );
}
