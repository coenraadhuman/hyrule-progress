import { useEffect } from 'preact/hooks';
import { t, tn } from '../i18n.ts';
import { exportOldApp, importOldApp, loadOldApp, oldApp, oldAppError, oldAppMsg, type OldApp } from './oldapp.ts';

function where(app: OldApp): string {
  const vars = { name: app.name ?? '', folder: app.folder ?? '' };
  if (!app.found) return t('oldapp.missing', vars);
  if (app.markers === null) return t('oldapp.foundSettings', vars);
  return tn('oldapp.found', app.markers ?? 0, vars);
}

function Buttons({ app }: { app: OldApp }) {
  return (
    <div class="game-row">
      <button type="button" id="oldapp-import" class="btn" disabled={!app.found} onClick={importOldApp}>{t('oldapp.import')}</button>
      {app.markers !== null && <button type="button" id="oldapp-export" class="btn" onClick={exportOldApp}>{t('oldapp.export')}</button>}
    </div>
  );
}

function Outcome() {
  return (
    <>
      {oldAppMsg.value && <div id="oldapp-msg" class="muted small">{oldAppMsg.value}</div>}
      {oldAppError.value && <div id="oldapp-err" class="err">{oldAppError.value}</div>}
    </>
  );
}

function Step({ app }: { app: OldApp }) {
  return (
    <div class="setup-step" id="oldapp-step">
      <h3>{t('oldapp.title', { name: app.name ?? '' })}</h3>
      <p class="muted small">{where(app)}</p>
      {app.settings && <p class="muted small">{t('oldapp.settings', { name: app.name ?? '' })}</p>}
      <Buttons app={app} />
      <p class="muted small">{t(app.markers === null ? 'oldapp.hintSettings' : 'oldapp.hint', { name: app.name ?? '' })}</p>
      <Outcome />
    </div>
  );
}

export function OldAppStep({ first = false }: { first?: boolean }) {
  useEffect(() => { void loadOldApp(); }, []);
  const app = oldApp.value;
  const offered = !first || app.settings || !!oldAppMsg.value;
  return app.available && offered ? <Step app={app} /> : null;
}
