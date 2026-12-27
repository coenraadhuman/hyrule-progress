// The side panel (index.html #panel): header, controls, the open tab (Tabs.tsx) and its footer.
import { Controls } from './Controls.tsx';
import { Header, SheetHandle } from './Header.tsx';
import { PanelFoot } from './PanelFoot.tsx';
import { TabSections } from './Tabs.tsx';

export function Panel() {
  return (
    <>
      <SheetHandle />
      <Header />
      <Controls />
      <TabSections />
      <PanelFoot />
    </>
  );
}
