"""python -m hyrule_progress, and the script PyInstaller builds the app from (an absolute import: PyInstaller runs this
file as a script, outside the package)."""

from hyrule_progress.app import run

run()
