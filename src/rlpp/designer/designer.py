"""The main window: it turns what the student does into requests to the other modules. See designer.md."""
import os
import sys

from PySide6.QtCore import QRect, Qt, QTimer
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (QApplication, QFileDialog, QMainWindow, QMessageBox, QStatusBar, QTabWidget,
                               QWidget)

from rlpp.canvas import MOVE, SELECT, STAMP, Canvas
from rlpp.config import ICONS_PATH, RESOURCES_PATH, SCALE_STEP
from rlpp.designer.widgets import CanvasView, SpriteTab, icon_button
from rlpp.exporter import LLM, REGULAR, RL, existing_scripts, export
from rlpp.object_types import types_by_tab
from rlpp.project_store import save_project
from rlpp.sprites import import_sprite

WINDOW_SIZE = (937, 559)
FRAME_MS = 30  # time between two drawings of the canvas
FIRST_TAB = 3


# CDD. MAIN_WINDOW
# main_window = MainWindow()
# interp. the designer. It owns the widgets and the last folder used. The drawing belongs to the CANVAS
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.canvas = Canvas()
        self.last_folder = RESOURCES_PATH
        self.setWindowTitle("Pygame Designer")
        self.setFixedSize(*WINDOW_SIZE)
        self.setStyleSheet("background-color: rgb(20,25,25)")
        self.setCentralWidget(QWidget(self))
        self.build_canvas_view()
        self.build_tabs()
        self.build_tools()
        self.build_menus()
        self.setStatusBar(QStatusBar(self))

        QShortcut(QKeySequence("Escape"), self).activated.connect(lambda: self.canvas.use_tool(SELECT))
        self.timer = QTimer(self)
        self.timer.timeout.connect(lambda: self.view.show_surface(self.canvas.render()))
        self.timer.start(FRAME_MS)

    # ---------- building the window ----------

    def build_canvas_view(self):
        self.view = CanvasView(self.centralWidget(), self.canvas.move_cursor)
        self.view.setGeometry(QRect(10, 20, 641, 480))

    # FD. build_tabs
    # Signature: None -> None
    def build_tabs(self):
        '''Create one tab for each OBJECT_TYPE, with its default sprite'''
        self.tabs = QTabWidget(self.centralWidget())
        self.tabs.setGeometry(QRect(720, 10, 206, 491))
        self.tabs.setStyleSheet("background-color: rgb(0, 30, 40); color: white;")
        for object_type in types_by_tab():
            self.tabs.addTab(self.build_tab(object_type), object_type.tab_title)
        self.tabs.setCurrentIndex(FIRST_TAB)

    def build_tab(self, object_type):
        tab = SpriteTab(on_pick=lambda sprite_path: self.canvas.pick_sprite(sprite_path, object_type.name),
                        on_add=lambda: self.add_sprite(tab))
        tab.add_sprite(object_type.default_sprite)
        return tab

    def build_tools(self):
        self.build_tool("select.png", 32, lambda: self.canvas.use_tool(SELECT))
        self.build_tool("stamp.png", 90, lambda: self.canvas.use_tool(STAMP))
        self.build_tool("trash.png", 150, lambda: self.canvas.remove_current())
        self.build_tool("rotate.png", 210, lambda: self.canvas.turn_current())
        self.build_tool("move.png", 270, lambda: self.canvas.use_tool(MOVE))

    def build_tool(self, icon_name, y, on_click):
        button = icon_button(self.centralWidget(), os.path.join(ICONS_PATH, icon_name), 30)
        button.setGeometry(QRect(660, y, 51, 51))
        button.setStyleSheet("background-color: rgb(20,35,32);")
        button.clicked.connect(on_click)

    def build_menus(self):
        self.menuBar().setStyleSheet("color:white")
        file_menu = self.menuBar().addMenu("File")
        file_menu.addAction("New")   # R-13: not connected yet
        file_menu.addAction("Load")  # R-13: not connected yet
        export_menu = self.menuBar().addMenu("Export")
        export_menu.addAction("As regular pygame objects").triggered.connect(lambda: self.export(REGULAR))
        export_menu.addAction("As AI agents").triggered.connect(lambda: self.export(RL))
        export_menu.addAction("As LMStudio endpoint").triggered.connect(lambda: self.export(LLM))

    # ---------- what the student asks for ----------

    # FD. add_sprite
    # Signature: SPRITE_TAB -> None
    def add_sprite(self, tab):
        '''Ask for an image, and offer it in a tab'''
        path, _ = QFileDialog.getOpenFileName(self, "Select Image", self.last_folder,
                                              "Images (*.png *.jpg *.jpeg);;All Files (*)")
        if path:
            self.last_folder = os.path.dirname(path)
            try:
                tab.add_sprite(import_sprite(path))
            except ValueError as error:
                QMessageBox.warning(None, "Image not added", str(error))

    # FD. export
    # Signature: SCRIPT -> None
    def export(self, script):
        '''Save the project and create its script
        Algorithm:
            ask where to save. If the student cancels, stop
            if there are scripts there already, ask before replacing them. If the answer is no, stop
            save the project, write the script, and say which file to run
        Nothing is written before the last step, so the drawing and the script always match
        '''
        # the dialogs have no parent, so they don't inherit the dark colors of the window
        path, _ = QFileDialog.getSaveFileName(None, "Save File", "config.json", "JSON Files (*.json);;All Files (*)")
        if not path or not self.confirm_replace(existing_scripts(path, script)):
            return
        saved_path = save_project(self.canvas.to_config(), path)
        script_path = os.path.normpath(export(saved_path, script)[0])
        QMessageBox.information(None, "Export finished", f"Your game is ready. Run this file:\n{script_path}")

    # FD. confirm_replace
    # Signature: [str, ...] -> bool
    def confirm_replace(self, paths):
        '''Ask before replacing scripts. With nothing to replace, there is nothing to ask'''
        if not paths:
            return True
        names = " and ".join(os.path.basename(path) for path in paths)
        answer = QMessageBox.question(
            None, "Replace your code?",
            f"This folder already has {names}.\nIf you replace it, any code you added will be lost. Replace?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)
        return answer == QMessageBox.StandardButton.Yes

    def mousePressEvent(self, event):
        if self.view.cursor_inside and event.button() == Qt.MouseButton.LeftButton:
            self.canvas.click()

    def wheelEvent(self, event):
        steps = event.angleDelta().y()
        if self.view.cursor_inside and steps != 0:
            self.canvas.scale_current(SCALE_STEP if steps > 0 else -SCALE_STEP)


# FD. main
# Signature: None -> None
def main():
    '''Open the designer, and wait until it is closed'''
    app = QApplication(sys.argv)
    app.setStyle("Fusion")  # the same look on every system; the Windows 11 style hides the borders
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
