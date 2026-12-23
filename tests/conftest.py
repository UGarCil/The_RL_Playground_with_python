"""Shared fixtures. Every test runs without a screen: SDL and Qt draw to memory."""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import json
import sys

import pytest
from PyQt5.QtWidgets import QApplication

from rlpp import constants
from rlpp.processor import map_json as export_regular
from rlpp.rl_processor import map_json as export_rl

SPRITES = constants.RESOURCES_PATH


@pytest.fixture(scope="session")
def qt_app():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def manager(monkeypatch):
    """A fresh object manager: the module-level one is shared by the whole program."""
    fresh = constants.DesignerObjectManager()
    monkeypatch.setattr(constants, "objectManager", fresh)
    monkeypatch.setitem(constants.cursor_settings, "MODE", "")
    monkeypatch.setitem(constants.cursor_settings, "POS", (0, 0))
    return fresh


@pytest.fixture
def place(manager):
    """Place an object on the canvas, as the user would: pick, scroll, turn, click."""
    def _place(object_type, sprite, pos=(100, 100), scrolls=0, turns=0):
        manager.create_new_gameObject(f"{SPRITES}/{sprite}", object_type)
        go = manager.current_go
        for _ in range(abs(scrolls)):
            go.scale(0.1 if scrolls > 0 else -0.1)
        for _ in range(turns):
            go.turnClockwise()
        go.rect.center = pos
        manager.processCurrentObject()
        return go
    return _place


@pytest.fixture
def config_file(manager, tmp_path):
    """Write the objects on the canvas to config.json, without the save dialog."""
    def _write():
        config = {name: [go.to_dict() for go in objects]
                  for name, objects in zip(manager.list_names, manager.gameObjects)}
        path = tmp_path / "config.json"
        path.write_text(json.dumps(config))
        return path
    return _write


@pytest.fixture
def run_export(config_file, tmp_path, monkeypatch):
    """Export the canvas and run the script up to its endless loop. Returns its names."""
    def _run(kind):
        path = config_file()
        if kind == "regular":
            export_regular(str(path))
            script = tmp_path / "output.py"
        else:
            pytest.importorskip("torch")
            export_rl(str(path))
            script = tmp_path / "rl_output.py"
            monkeypatch.syspath_prepend(str(tmp_path))
            sys.modules.pop("Model", None)
        monkeypatch.chdir(tmp_path)
        setup, loop, _ = script.read_text().partition("while True:")
        assert loop, "the exported script has no main loop"
        names = {"__name__": "exported"}
        exec(compile(setup, str(script), "exec"), names)
        return names
    return _run
