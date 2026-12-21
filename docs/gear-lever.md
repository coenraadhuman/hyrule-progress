# Install and update the AppImage with Gear Lever

On Linux (and a Steam Deck in Desktop Mode), [Gear Lever](https://github.com/mijorus/gearlever) puts the Hyrule
Progress AppImage in your app menu and updates it from this project's GitHub releases.

## Install

1. Install Gear Lever from Flathub (`it.mijorus.gearlever`): from your software centre (Discover on a Steam Deck), or
   `flatpak install flathub it.mijorus.gearlever`.
2. Download `HyruleProgress-linux-x86_64.AppImage` from [Releases](../../../releases/latest) (on ARM64, the
   experimental `HyruleProgress-linux-aarch64.AppImage`).
3. Open it with Gear Lever (drag it onto Gear Lever's window, or open it with Gear Lever from your file manager),
   click **Unlock** if it asks, then **Move to the app menu**. Gear Lever moves it into its folder (`~/AppImages`
   unless you chose another) and Hyrule Progress is in your app menu.

## Updates

The AppImage carries no update information of its own, so tell Gear Lever where its releases are, once:

1. In Gear Lever, click **Hyrule Progress** and scroll to **Update management**.
2. Set **Source** to **Github** and fill in:
   - **Username/Repo**: `coenraadhuman/hyrule-progress`
   - **Release file name**: `HyruleProgress-linux-x86_64.AppImage` (or `HyruleProgress-linux-aarch64.AppImage`).
     The name has no version in it, so no `*` is needed.
   - **Allow pre-releases**: off.
3. Go back to the list and click **Check for updates**: Gear Lever finds the latest release and offers to update.

An older Gear Lever asks for a release URL instead; give it with `*` for the release tag:
`https://github.com/coenraadhuman/hyrule-progress/releases/download/*/HyruleProgress-linux-x86_64.AppImage`

Or from a terminal, pointing at the AppImage in Gear Lever's folder:

```sh
flatpak run it.mijorus.gearlever --set-update-source ~/AppImages/HyruleProgress-linux-x86_64.AppImage \
  --manager GithubUpdater repo=coenraadhuman/hyrule-progress \
  repo_filename=HyruleProgress-linux-x86_64.AppImage allow_prereleases=0
flatpak run it.mijorus.gearlever --list-updates
```

## Your data

Updating swaps only the AppImage: your settings, markers and the map data built from your game files stay in
`~/.local/share/HyruleProgress`. When an update changes what is built from the game files, the app rebuilds it on
its own at the next start.

Portable mode (a `portable.txt` next to the AppImage, see [Settings](features/settings.md)) keeps everything next to
the AppImage: Gear Lever moves the AppImage into its own folder, so leave portable mode off when you use Gear Lever.
