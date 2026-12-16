// Reloading the page (a game switched, setup done, the language changed): one place, so a test can stand in for it.
export const page = {
  reload: (): void => location.reload(),
};
