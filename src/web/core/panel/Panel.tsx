// The side panel (index.html #panel): header, controls, and each tab's summary and list (style.css shows the shown
// tab's from the body's tab-* class, main.tsx).
import { Controls } from './Controls.tsx';
import { Header } from './Header.tsx';
import { Legend } from './Legend.tsx';
import { OutfitSummary, Outfits } from './Outfits.tsx';
import { PanelFoot } from './PanelFoot.tsx';
import { QuestSummary, Quests } from './Quests.tsx';
import { Summary } from './Summary.tsx';

export function Panel() {
  return (
    <>
      <Header />
      <Controls />
      <section id="summary" class="summary view-map"><Summary /></section>
      <section id="legend" class="legend view-map"><Legend /></section>
      <section id="qsummary" class="summary view-quests"><QuestSummary /></section>
      <section id="quests" class="quests view-quests"><Quests /></section>
      <section id="osummary" class="summary view-outfits"><OutfitSummary /></section>
      <section id="outfits" class="quests outfits view-outfits"><Outfits /></section>
      <PanelFoot />
    </>
  );
}
