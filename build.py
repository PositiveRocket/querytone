"""Builds the app into one file, build/Querytone.exe, which runs on PCs without Python.

Run:    python build.py

The first time takes longer, as it downloads the tools it needs. Those are kept in a
temporary folder, separate from your own Python packages.
"""

import os
import subprocess
import sys
import tempfile
import venv
from pathlib import Path

NAME = "Querytone"
PYINSTALLER = "pyinstaller==6.22.3"

PROJECT = Path(__file__).parent
OUTPUT = PROJECT / "build"
WORK = Path(tempfile.gettempdir()) / "querytone-build"
TOOLS = WORK / f"python{sys.version_info.major}.{sys.version_info.minor}"
PYTHON = TOOLS / "Scripts" / "python.exe"
WIN32MORE = TOOLS / "Lib" / "site-packages" / "win32more"

# Files that the app reads while running: {where they are: which folder they go in}
FILES = {
    PROJECT / "querytone.svg": ".",
    PROJECT / "querytone.ico": ".",
    WIN32MORE / "dll" / "x64": "win32more/dll/x64",
    WIN32MORE / "winui3" / "app.xaml": "win32more/winui3",
}


def run(*command):
    # With only Windows on the PATH, no DLLs from other programs end up in the app.
    windows = os.environ["SystemRoot"]
    path = os.pathsep.join([rf"{windows}\System32", windows])
    subprocess.run([str(part) for part in command], check=True, env={**os.environ, "PATH": path})


if not PYTHON.exists():
    print("Setting up the build tools...")
    venv.create(TOOLS, with_pip=True)
run(PYTHON, "-m", "pip", "install", "--quiet", "--disable-pip-version-check",
    PYINSTALLER, "-r", PROJECT / "requirements.txt")  # fmt: skip

print(f"Building {NAME}...")
add_files = [f"--add-data={source}{os.pathsep}{folder}" for source, folder in FILES.items()]
run(PYTHON, "-m", "PyInstaller", "--noconfirm", "--log-level=WARN", "--onefile", "--windowed",
    "--name", NAME, "--icon", PROJECT / "querytone.ico", *add_files,
    "--distpath", OUTPUT, "--workpath", WORK / "work", "--specpath", WORK,
    PROJECT / "main.py")  # fmt: skip

print(f"Done: {OUTPUT / NAME}.exe")
