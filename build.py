"""Builds the app into one file, build/Querytone.exe, which runs on PCs without Python
or the Windows App Runtime.

Run:    python build.py

The first time takes longer, as it downloads the tools it needs. Those are kept in a
temporary folder, separate from your own Python packages.
"""

import io
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import venv
import xml.etree.ElementTree as ET
import zipfile
from fnmatch import fnmatch
from pathlib import Path

NAME = "Querytone"
PYINSTALLER = "pyinstaller==6.22.3"
RUNTIME = "2.6.5"  # Windows App Runtime; must match the version that win32more is made for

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
    WIN32MORE / "dll/x64/Microsoft.Graphics.Canvas.dll": "win32more/dll/x64",
    WIN32MORE / "winui3" / "app.xaml": "win32more/winui3",
}

# The parts of the Windows App Runtime that draw the window. The rest (AI, widgets and so on)
# would double the size of the app.
RUNTIME_URL = (
    "https://api.nuget.org/v3-flatcontainer/microsoft.windowsappsdk.runtime/"
    f"{RUNTIME}/microsoft.windowsappsdk.runtime.{RUNTIME}.nupkg"
)
RUNTIME_PACKAGE = "tools/MSIX/win10-x64/Microsoft.WindowsAppRuntime.2.msix"
RUNTIME_FILES = [
    "CoreMessagingXP.dll", "dcompi.dll", "dwmcorei.dll", "DWriteCore.dll", "marshal.dll",
    "MRM.dll", "resources.pri", "WinUIEdit.dll", "wuceffectsi.dll", "en-us/Microsoft.UI.Xaml.dll.mui",
    "Microsoft.DirectManipulation.dll", "Microsoft.Graphics.Display.dll",
    "Microsoft.InputStateManager.dll", "Microsoft.Internal.FrameworkUdk.dll",
    "Microsoft.UI.dll", "Microsoft.UI.Composition.OSSupport.dll", "Microsoft.UI.Input.dll",
    "Microsoft.UI.Windowing.dll", "Microsoft.UI.Windowing.Core.dll", "Microsoft.UI.Xaml.dll",
    "Microsoft.UI.Xaml.Controls.dll", "Microsoft.UI.Xaml.Internal.dll",
    "Microsoft.UI.Xaml.Resources.*.dll", "Microsoft.UI.Xaml/Assets/*.png",
    "Microsoft.Windows.ApplicationModel.Resources.dll", "Microsoft.WindowsAppRuntime.dll",
]  # fmt: skip

# Tells Windows which file each part of the runtime is in. window.py sets the folder.
MANIFEST = """<assembly xmlns="urn:schemas-microsoft-com:asm.v1" manifestVersion="1.0"
    xmlns:v3="urn:schemas-microsoft-com:asm.v3" xmlns:winrt="urn:schemas-microsoft-com:winrt.v1">
  <compatibility xmlns="urn:schemas-microsoft-com:compatibility.v1">
    <application><supportedOS Id="{8e0f7a12-bfb3-4fe8-b9a5-48fd50a15a9a}"/></application>
  </compatibility>
%s
</assembly>"""
MANIFEST_FILE = """  <v3:file name="%s" loadFrom="%%MICROSOFT_WINDOWSAPPRUNTIME_BASE_DIRECTORY%%%s">
%s
  </v3:file>"""
MANIFEST_CLASS = """    <winrt:activatableClass name="%s" threadingModel="both"/>"""


def run(*command):
    # With only Windows on the PATH, no DLLs from other programs end up in the app.
    windows = os.environ["SystemRoot"]
    path = os.pathsep.join([rf"{windows}\System32", windows])
    subprocess.run([str(part) for part in command], check=True, env={**os.environ, "PATH": path})


def get_runtime():
    """Download the Windows App Runtime. Returns the folder with its files, and the manifest."""
    folder = WORK / f"runtime-{RUNTIME}"
    download = WORK / f"runtime-{RUNTIME}.nupkg"
    if not download.exists():
        print("Downloading the Windows App Runtime...")
        unfinished = download.with_suffix(".part")
        with urllib.request.urlopen(RUNTIME_URL) as response, open(unfinished, "wb") as file:
            shutil.copyfileobj(response, file)
        unfinished.replace(download)

    shutil.rmtree(folder, ignore_errors=True)  # in case RUNTIME_FILES has changed
    with zipfile.ZipFile(download) as outer:
        package = zipfile.ZipFile(io.BytesIO(outer.read(RUNTIME_PACKAGE)))
    for name in package.namelist():
        if any(fnmatch(name, part) for part in RUNTIME_FILES):
            package.extract(name, folder)

    files = []
    for server in ET.fromstring(package.read("AppxManifest.xml")).iterfind(".//{*}InProcessServer"):
        name = server.findtext("{*}Path")
        if (folder / name).exists():
            classes = [c.get("ActivatableClassId") for c in server.iterfind("{*}ActivatableClass")]
            files.append(MANIFEST_FILE % (name, name, "\n".join(MANIFEST_CLASS % c for c in classes)))
    manifest = WORK / "app.manifest"
    manifest.write_text(MANIFEST % "\n".join(files), encoding="utf-8")
    return folder, manifest


if not PYTHON.exists():
    print("Setting up the build tools...")
    venv.create(TOOLS, with_pip=True)
run(PYTHON, "-m", "pip", "install", "--quiet", "--disable-pip-version-check",
    PYINSTALLER, "-r", PROJECT / "requirements.txt")  # fmt: skip

runtime, manifest = get_runtime()
FILES[runtime] = "."

print(f"Building {NAME}...")
add_files = [f"--add-data={source}{os.pathsep}{folder}" for source, folder in FILES.items()]
run(PYTHON, "-m", "PyInstaller", "--noconfirm", "--log-level=WARN", "--onefile", "--windowed",
    "--exclude-module", "setuptools",
    "--name", NAME, "--icon", PROJECT / "querytone.ico",
    "--manifest", manifest, *add_files,
    "--distpath", OUTPUT, "--workpath", WORK / "work", "--specpath", WORK,
    PROJECT / "main.py")  # fmt: skip

print(f"Done: {OUTPUT / NAME}.exe")
