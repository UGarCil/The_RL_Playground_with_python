"""Shared fixtures. Every test runs without a screen: SDL and Qt draw to memory."""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import json
import sys

import pytest
from fake_lm_studio import FakeLMStudio
from PySide6.QtWidgets import QApplication

from rlpp.canvas import Canvas
from rlpp.config import RESOURCES_PATH as SPRITES
from rlpp.exporter import LLM, export
from rlpp.processor import map_json as export_regular
from rlpp.rl_processor import map_json as export_rl


@pytest.fixture(scope="session")
def qt_app():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def canvas():
    return Canvas()


@pytest.fixture
def place(canvas):
    """Place an object on the canvas, as the user would: pick, scroll, turn, click."""
    def _place(object_type, sprite, pos=(100, 100), scrolls=0, turns=0):
        canvas.pick_sprite(f"{SPRITES}/{sprite}", object_type)
        placed = canvas.current
        for _ in range(abs(scrolls)):
            canvas.scale_current(0.1 if scrolls > 0 else -0.1)
        for _ in range(turns):
            canvas.turn_current()
        canvas.move_cursor(pos)
        canvas.render()
        canvas.click()
        return placed
    return _place


@pytest.fixture
def config_file(canvas, tmp_path):
    """Write the canvas to config.json, pointing at the original sprites."""
    def _write():
        path = tmp_path / "config.json"
        path.write_text(json.dumps(canvas.to_config()))
        return path
    return _write


@pytest.fixture
def lm_studio(monkeypatch):
    """A fake LM Studio. Call connect() after the script has imported its Brain, so it never asks the real one."""
    fake = FakeLMStudio()
    fake.connect = lambda: monkeypatch.setattr(sys.modules["Brain"], "URL", fake.url)
    yield fake
    fake.close()


@pytest.fixture
def run_export(config_file, tmp_path, monkeypatch):
    """Export the canvas and run the script up to its endless loop. Returns its names."""
    def _run(kind):
        path = config_file()
        if kind == "regular":
            export_regular(str(path))
            script = tmp_path / "output.py"
        elif kind == "llm":
            export(str(path), LLM)
            script = tmp_path / "llm_output.py"
            monkeypatch.syspath_prepend(str(tmp_path))
            sys.modules.pop("Brain", None)
        else:
            pytest.importorskip("torch")
            export_rl(str(path))
            script = tmp_path / "rl_output.py"
            monkeypatch.syspath_prepend(str(tmp_path))
            sys.modules.pop("Model", None)
        monkeypatch.chdir(tmp_path)
        setup, loop, _ = script.read_text().partition("while True:")
        assert loop, "the exported script has no main loop"
        names = {"__name__": "exported", "__file__": str(script)}
        exec(compile(setup, str(script), "exec"), names)
        return names
    return _run
