import { t } from '../i18n.ts';

export function DlcBadge({ dlc }: { dlc?: boolean }) {
  if (!dlc) return null;
  return <> <span class="badge">{t('pop.dlc')}</span></>;
}
