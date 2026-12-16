// What the panel and dialogs ask the map to do. The map (map/index.ts) fills these in as it starts, so the panel
// never imports OpenLayers (and its tests run without it).
export const commands = {
  showQuest: (_id: string, _goal: boolean): void => {},
  showOutfitSource: (_id: string, _source: number): void => {},
  showPlace: (_cat: string, _i: number): void => {},
  focusLink: (): void => {},
  closePopup: (): void => {},
  setMini: (_on: boolean): void => {},
};
