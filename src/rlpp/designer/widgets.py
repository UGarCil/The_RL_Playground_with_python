"""The pieces of the main window. They know how to look, not what the canvas does. See designer.md."""
import pygame
from PySide6.QtCore import QRect, QSize, Qt
from PySide6.QtGui import QFont, QIcon, QImage, QPixmap
from PySide6.QtWidgets import QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget


# FD. icon_button
# Signature: QWidget, str, int -> QPushButton
def icon_button(parent, image_path, icon_side):
    '''A button with an image and no text'''
    button = QPushButton(parent)
    button.setIcon(QIcon(QPixmap(image_path)))
    button.setIconSize(QSize(icon_side, icon_side))
    return button


# CDD. CANVAS_VIEW
# canvas_view = CanvasView(parent, on_cursor_moved)
# interp. the label that shows the canvas, and tells where the mouse is
# - cursor_inside: whether the mouse is over the canvas
class CanvasView(QLabel):
    def __init__(self, parent, on_cursor_moved):
        super().__init__(parent)
        self.setMouseTracking(True)
        self.setStyleSheet("background-color: rgb(60, 60, 60);")
        self.on_cursor_moved = on_cursor_moved
        self.cursor_inside = False

    # FD. show_surface
    # Signature: pygame.Surface -> None
    def show_surface(self, surface):
        '''Show a pygame drawing'''
        width, height = surface.get_size()
        pixels = pygame.image.tobytes(surface, "RGB")
        self.setPixmap(QPixmap.fromImage(QImage(pixels, width, height, 3 * width, QImage.Format.Format_RGB888)))

    def mouseMoveEvent(self, event):
        position = event.position().toPoint()
        self.on_cursor_moved((position.x(), position.y()))

    def enterEvent(self, event):
        self.cursor_inside = True

    def leaveEvent(self, event):
        self.cursor_inside = False


# CDD. SPRITE_TAB
# sprite_tab = SpriteTab(on_pick, on_add)
# interp. the tab of one OBJECT_TYPE: a column of sprites to pick from, and a "+" button to add one
class SpriteTab(QWidget):
    def __init__(self, on_pick, on_add):
        super().__init__()
        self.on_pick = on_pick
        panel = QWidget(self)
        panel.setGeometry(QRect(10, 10, 181, 451))

        add_button = QPushButton("+", panel)
        add_button.setGeometry(QRect(70, 420, 41, 23))
        font = QFont()
        font.setPointSize(12)
        add_button.setFont(font)
        add_button.setStyleSheet("color: rgb(255, 255, 255);")
        add_button.clicked.connect(lambda: on_add())

        scroll_area = QScrollArea(panel)
        scroll_area.setGeometry(QRect(0, 0, 181, 411))
        scroll_area.setWidgetResizable(True)
        column = QWidget()
        self.sprites = QVBoxLayout(column)
        scroll_area.setWidget(column)

    # FD. add_sprite
    # Signature: SPRITE_PATH -> None
    def add_sprite(self, sprite_path):
        '''Add a button that picks this sprite'''
        button = icon_button(None, sprite_path, 40)
        button.setFixedSize(QSize(60, 60))
        button.clicked.connect(lambda: self.on_pick(sprite_path))
        self.sprites.addWidget(button, 0, Qt.AlignmentFlag.AlignHCenter)
