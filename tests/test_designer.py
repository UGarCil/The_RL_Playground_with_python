"""The main window: what the student clicks reaches the canvas and the project."""
import json

import pytest
from PySide6.QtCore import QEvent, QPoint, Qt
from PySide6.QtGui import QAction
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QFileDialog, QMessageBox, QPushButton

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


@pytest.mark.req("R-04")
@pytest.mark.parametrize("answer", ["", "config.json"])
def test_save_dialog_writes_the_project_or_nothing(window, tmp_path, monkeypatch, answer):
    path = str(tmp_path / answer) if answer else ""
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (path, ""))
    monkeypatch.setattr(QMessageBox, "information", lambda *a, **k: None)
    [action] = [a for a in window.findChildren(QAction) if a.text() == "As regular pygame objects"]
    action.trigger()
    if answer:
        assert json.loads((tmp_path / answer).read_text())["agents"] == []
    else:
        assert list(tmp_path.iterdir()) == []
