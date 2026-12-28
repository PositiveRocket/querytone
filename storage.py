"""Reading and writing the app's saved files. They live in DATA_FOLDER (see settings.py)."""

import json


def load(file, default):
    """Return what was saved in the file, or the default if there is nothing usable."""
    try:
        data = json.loads(file.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default
    except ValueError:
        data = None
    if type(data) is not type(default):  # the file is damaged, so set it aside
        file.replace(file.with_suffix(".damaged"))
        return default
    return data


def save(file, data):
    file.parent.mkdir(parents=True, exist_ok=True)
    # Write a new file first, so that a crash halfway can't damage the old one.
    new_file = file.with_suffix(".new")
    new_file.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    new_file.replace(file)
