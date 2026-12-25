"""The screens the page is checked on: phones and tablets held upright and sideways, and two computers."""

from dataclasses import dataclass

from playwright.sync_api import ViewportSize

# src/web/core/layout.ts DRAWER_MEDIA: the panel is a drawer at or under these, and on a touch screen held upright
DRAWER_WIDTH = 760
DRAWER_HEIGHT = 500
SHEET_WIDTH = 600  # layout.ts SHEET_MEDIA: a phone held upright has a sheet from the bottom


@dataclass(frozen=True)
class Screen:
    name: str
    width: int
    height: int
    touch: bool = True

    @property
    def viewport(self) -> ViewportSize:
        return ViewportSize(width=self.width, height=self.height)

    @property
    def drawer(self) -> bool:
        upright = self.touch and self.height > self.width
        return self.width <= DRAWER_WIDTH or self.height <= DRAWER_HEIGHT or upright

    @property
    def sheet(self) -> bool:
        return self.width <= SHEET_WIDTH and self.height > self.width

    @property
    def panel(self) -> str:
        return 'a sheet' if self.sheet else 'a drawer' if self.drawer else 'beside the map'

    def turned(self) -> Screen:
        return Screen(f'{self.name} sideways', self.height, self.width, self.touch)

    def __str__(self) -> str:
        return f'{self.name} ({self.width} x {self.height}, {self.panel})'


UPRIGHT = (
    Screen('iPhone SE', 375, 667),
    Screen('iPhone 17', 402, 874),
    Screen('Pixel 7', 412, 915),
    Screen('iPad mini', 768, 1024),
    Screen('Galaxy Tab S4', 712, 1138),
)
SCREENS = (
    *UPRIGHT,
    *(screen.turned() for screen in UPRIGHT),
    Screen('PC', 1400, 860, touch=False),
    Screen('Small laptop', 1280, 720, touch=False),
)
