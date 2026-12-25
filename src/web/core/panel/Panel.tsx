// The side panel (index.html #panel): header, controls, and each tab's summary and list (style.css shows the shown
// tab's from the body's tab-* class, main.tsx).
import { Controls } from './Controls.tsx';
import { Header, SheetHandle } from './Header.tsx';
import { Legend } from './Legend.tsx';
import { OutfitSummary, Outfits } from './Outfits.tsx';
import { PanelFoot } from './PanelFoot.tsx';
import { QuestSummary, Quests } from './Quests.tsx';
import { ArmorSpoilers, QuestSpoilers } from './Spoilers.tsx';
import { Summary } from './Summary.tsx';

function MapTab() {
  return (
    <>
      <section id="summary" class="summary view-map"><Summary /></section>
      <section id="legend" class="legend view-map"><Legend /></section>
    </>
  );
}

function QuestsTab() {
  return (
    <>
      <section id="qsummary" class="summary view-quests"><QuestSummary /></section>
      <section id="quests" class="quests view-quests"><QuestSpoilers /><Quests /></section>
    </>
  );
}

function OutfitsTab() {
  return (
    <>
      <section id="osummary" class="summary view-outfits"><OutfitSummary /></section>
      <section id="outfits" class="quests outfits view-outfits"><ArmorSpoilers /><Outfits /></section>
    </>
  );
}

function TabSections() {
  return (
    <>
      <MapTab />
      <QuestsTab />
      <OutfitsTab />
    </>
  );
}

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
