"""The part of the release notes that is the same in every release: downloads, where to start, the docs and the
build it came from. It goes on the GitHub release only, not in CHANGELOG.md: once semantic-release has published the
release with the changes from the commits, @semantic-release/exec's successCmd (.releaserc.json) runs this with
--append, which adds it under them with the GitHub CLI (`gh`, GH_TOKEN). Without --append it prints the block.

    python src/python/hyrule_release/release_notes.py 1.7.0
    python src/python/hyrule_release/release_notes.py 1.7.0 --append
"""

import os
import re
import subprocess
import sys

DOWNLOADS = [
    ('Windows', 'HyruleProgress.exe', "double-click it (the exe isn't code-signed: *More info* → *Run anyway*)"),
    ('Linux, Steam Deck', 'HyruleProgress-linux-x86_64', '`chmod +x` it and run it; the map opens in your browser'),
    (
        'Linux, Steam Deck (experimental)',
        'HyruleProgress-linux-x86_64.AppImage',
        'the same as an AppImage: `chmod +x` it and run it',
    ),
    ('Linux ARM64 (experimental)', 'HyruleProgress-linux-aarch64.AppImage', '`chmod +x` it and run it'),
    (
        'macOS, Apple Silicon (experimental)',
        'HyruleProgress-macos-arm64.zip',
        "unzip it, move the app to Applications; it isn't notarised: Control-click it → *Open* the first time",
    ),
]


# git@github.com:owner/repo.git, ssh://git@github.com/owner/repo, https://github.com/owner/repo.git
REMOTE = re.compile(r'^(?:[\w.+-]+://)?(?:[^@/]+@)?(?P<host>[^/:]+)(?::\d+)?[:/](?P<path>[^/]+/[^/]+?)(?:\.git)?/?$')


def repo_url():
    """The repository this runs in: GitHub Actions' GITHUB_SERVER_URL / GITHUB_REPOSITORY, else the git remote
    `origin` (running it by hand)."""
    repo = os.environ.get('GITHUB_REPOSITORY')
    if repo:
        return f'{os.environ.get("GITHUB_SERVER_URL", "https://github.com")}/{repo}'
    try:
        remote = subprocess.run(
            ['git', 'remote', 'get-url', 'origin'],
            check=True,
            capture_output=True,
            text=True,
            cwd=os.path.dirname(os.path.abspath(__file__)),
        ).stdout.strip()
    except OSError, subprocess.CalledProcessError:
        remote = ''
    m = REMOTE.match(remote)
    if not m:
        sys.exit('release_notes.py: no GITHUB_REPOSITORY and no usable git remote "origin"')
    return f'https://{m["host"]}/{m["path"]}'


def render(version):
    url = repo_url()
    lines = [
        '### Download',
        '',
        '| System | File | Then |',
        '| --- | --- | --- |',
        *(
            f'| {system} | [`{name}`]({url}/releases/download/v{version}/{name}) | {then} |'
            for system, name, then in DOWNLOADS
        ),
        '',
        'First time? You need Savage Wind set up with your game files (game 1.9.0). The app builds its map from them: '
        f'[Get started]({url}#get-started). Updating keeps your settings; the app rebuilds its data from your game '
        'files once if this version needs it.',
        '',
        '### Documentation',
        '',
        f'- [README]({url}/blob/v{version}/README.md): what it does and how to set it up',
        f'- [Features]({url}/blob/v{version}/docs/features/README.md), '
        f'[live position, target and teleport]({url}/blob/v{version}/docs/features/live.md)',
        f'- [Changelog]({url}/blob/v{version}/CHANGELOG.md): every release',
    ]
    run_id, sha = os.environ.get('GITHUB_RUN_ID'), os.environ.get('GITHUB_SHA')
    if run_id or sha:
        lines += ['', '### Build', '']
        if run_id:
            lines.append(f'- Workflow run: {url}/actions/runs/{run_id}')
        if sha:
            lines.append(f'- Commit: `{sha}`')
    return '\n'.join(lines) + '\n'


def append(version):
    """Add the block under the published release's notes (once: a second run changes nothing)."""
    tag, block = version, render(version)  # tags are the plain version (.releaserc.json)
    body = subprocess.run(
        ['gh', 'release', 'view', tag, '--json', 'body', '-q', '.body'], check=True, capture_output=True, text=True
    ).stdout
    if block.split('\n', 1)[0] in body:
        return
    subprocess.run(
        ['gh', 'release', 'edit', tag, '--notes-file', '-'], input=body.rstrip() + '\n\n' + block, check=True, text=True
    )


if __name__ == '__main__':
    if '--append' in sys.argv[2:]:
        append(sys.argv[1])
    else:
        sys.stdout.write(render(sys.argv[1]))
