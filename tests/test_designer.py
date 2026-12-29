"""The main window: what the student clicks reaches the canvas and the project."""
import subprocess
import sys

import pytest
from PySide6.QtCore import QEvent, QPoint, Qt
from PySide6.QtGui import QAction
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QFileDialog, QMessageBox, QPushButton

from rlpp.config import RESOURCES_PATH
from rlpp.designer import MainWindow


@pytest.fixture
def window(qt_app):
    window = MainWindow()
    window.timer.stop()
    yield window
    window.close()


@pytest.mark.req("R-01")
def test_window_has_a_tab_per_type(window):
    assert [window.tabs.tabText(i) for i in range(window.tabs.count())] == ["Agents", "Walls", "Enemies", "Food"]


@pytest.mark.req("R-01")
@pytest.mark.parametrize("tab,name", enumerate(["agent", "wall", "enemy", "food"]))
def test_clicks_on_a_sprite_and_on_the_canvas_place_an_object(window, qt_app, tab, name):
    window.tabs.setCurrentIndex(tab)
    [sprite] = [b for b in window.tabs.widget(tab).findChildren(QPushButton) if b.text() == ""]
    QTest.mouseClick(sprite, Qt.MouseButton.LeftButton)
    QTest.mouseClick(window.view, Qt.MouseButton.LeftButton, pos=QPoint(50, 60))
    assert window.canvas.all_objects() == [], "clicks only count while the mouse is over the canvas"
    qt_app.sendEvent(window.view, QEvent(QEvent.Type.Enter))
    QTest.mouseClick(window.view, Qt.MouseButton.LeftButton, pos=QPoint(50, 60))
    assert len(window.canvas.objects[name]) == 1


MENU = {"regular": "As regular pygame objects", "rl": "As AI agents", "llm": "As LMStudio endpoint"}
FILES = {"regular": {"output.py"}, "rl": {"rl_output.py", "Model.py"},
         "llm": {"llm_output.py", "Brain.py"}}
YES, NO = QMessageBox.StandardButton.Yes, QMessageBox.StandardButton.No


@pytest.fixture
def export(window, tmp_path, monkeypatch):
    """Export from the menu, answering the dialogs. Returns the questions that were asked."""
    def _export(kind, name="config.json", replace=None):
        questions = []
        monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(tmp_path / name) if name else "", ""))
        monkeypatch.setattr(QMessageBox, "information", lambda *a, **k: None)
        monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: questions.append(a[2]) or replace)
        [action] = [a for a in window.findChildren(QAction) if a.text() == MENU[kind]]
        action.trigger()
        return questions
    return _export


def contents(folder):
    return {p.name: p.read_bytes() for p in folder.iterdir() if p.is_file()}


@pytest.mark.req("R-08")
@pytest.mark.parametrize("kind", MENU)
@pytest.mark.parametrize("name", ["config.json", "game"])
def test_export_menu_creates_the_script(export, tmp_path, kind, name):
    assert export(kind, name) == [], "there is nothing to replace, so nothing to ask"
    assert set(contents(tmp_path)) == FILES[kind] | {name if name.endswith(".json") else name + ".json"}


@pytest.mark.req("R-08")
@pytest.mark.parametrize("kind", MENU)
def test_cancelling_the_save_dialog_writes_nothing(export, tmp_path, kind):
    export(kind, name="")
    assert list(tmp_path.iterdir()) == []


@pytest.mark.req("R-09")
@pytest.mark.parametrize("kind", MENU)
@pytest.mark.parametrize("answer,is_replaced", [(NO, False), (YES, True)])
def test_edited_scripts_are_replaced_only_if_the_student_agrees(window, export, tmp_path, kind, answer, is_replaced):
    export(kind)
    for name in FILES[kind]:
        (tmp_path / name).write_text("# my work")
    before = contents(tmp_path)
    window.canvas.pick_sprite(f"{RESOURCES_PATH}/agents/agent_0.png", "agent")
    window.canvas.click()

    [question] = export(kind, replace=answer)
    assert all(name in question for name in FILES[kind])
    after = contents(tmp_path)
    assert {name for name in before if after[name] != before[name]} == (set(before) if is_replaced else set())
    assert (tmp_path / "images").exists() is True
    assert any((tmp_path / "images").iterdir()) is is_replaced


@pytest.mark.req("R-09")
def test_the_other_kind_of_script_is_left_alone(export, tmp_path):
    export("rl")
    (tmp_path / "rl_output.py").write_text("# my work")
    assert export("regular") == []
    assert (tmp_path / "rl_output.py").read_text() == "# my work"


@pytest.mark.req("R-11")
@pytest.mark.parametrize("kind", MENU)
def test_a_game_runs_after_its_folder_is_moved(window, export, tmp_path, kind):
    """Run the real script, from another folder, with the project moved to a path with accents."""
    if kind == "rl":
        pytest.importorskip("torch")
    window.canvas.pick_sprite(f"{RESOURCES_PATH}/agents/agent_0.png", "agent")
    window.canvas.click()
    export(kind, name="config.json")
    moved = tmp_path / "José"
    moved.mkdir()
    for path in [p for p in tmp_path.iterdir() if p != moved]:
        path.rename(moved / path.name)
    script = moved / {"regular": "output.py", "rl": "rl_output.py", "llm": "llm_output.py"}[kind]
    # stop at the first frame, as if the student closed the window
    script.write_text(script.read_text(encoding="utf-8").replace(
        "while True:", "pygame.event.post(pygame.event.Event(pygame.QUIT))\nwhile True:"), encoding="utf-8")
    result = subprocess.run([sys.executable, str(script)], cwd=tmp_path, capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stderr


@pytest.mark.req("R-01")
@pytest.mark.parametrize("is_image", [True, False])
def test_plus_button_adds_a_sprite_or_explains_why_not(window, tmp_path, monkeypatch, is_image):
    chosen = tmp_path / "ship.png"
    chosen.write_bytes(open(f"{RESOURCES_PATH}/agents/ship.png", "rb").read() if is_image else b"hello")
    warnings = []
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a, **k: (str(chosen), ""))
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: warnings.append(a[2]))
    tab = window.tabs.widget(0)
    [plus] = [b for b in tab.findChildren(QPushButton) if b.text() == "+"]
    QTest.mouseClick(plus, Qt.MouseButton.LeftButton)
    assert tab.sprites.count() == (2 if is_image else 1)
    assert len(warnings) == (0 if is_image else 1)
