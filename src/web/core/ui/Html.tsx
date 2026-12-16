// Words of the app's own that hold markup (only from our own files, i18n/): shown as markup.
import { t } from '../i18n.ts';

interface Props {
  k: string;
  vars?: Record<string, string | number>;
  tag?: 'p' | 'span' | 'div';
  class?: string;
}
export function Html({ k, vars, tag: Tag = 'span', class: cls }: Props) {
  return <Tag class={cls} dangerouslySetInnerHTML={{ __html: t(k, vars) }} />;
}
