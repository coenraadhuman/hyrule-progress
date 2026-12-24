"""Tears of the Kingdom's map icons: the set a build draws."""

from hyrule_progress.games.totk import build_icons, versions


def test_the_icons_are_marked_with_the_version_the_app_checks_them_by():
    assert build_icons.icon_set(rf=None).version == versions.ICONS_VERSION
