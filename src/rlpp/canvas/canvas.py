"""The canvas: the objects of the game being drawn, and the tools that edit them. See canvas.md."""
import pygame

from rlpp.config import MAX_SIDE, MIN_SIDE, SCREEN
from rlpp.object_types import OBJECT_TYPES

BACKGROUND_COLOR = (30, 30, 30)
SELECTION_COLOR = "green"

# DD-07. TOOL
# tool = one of PLACE, STAMP, SELECT, MOVE
# interp. what a click on the canvas does. The full state x event table is in data_definitions.md
PLACE = ""
STAMP = "STAMP"
SELECT = "SELECT"
MOVE = "MOVE"


# CDD-03. CANVAS_OBJECT
# canvas_object = CanvasObject(object_type, sprite_path)
# interp. an object of the game, where:
# - object_type: the name of its OBJECT_TYPE
# - angle: degrees, clockwise
# - scale_factor: size relative to the original sprite
# - placed: False while it follows the cursor
# - image, rect: DERIVED from the original sprite, scale_factor and angle. The center of rect is its position
class CanvasObject:
    def __init__(self, object_type, sprite_path):
        self.object_type = object_type
        self.sprite_path = sprite_path
        self.orig_image = pygame.image.load(sprite_path)  # never modified, so changes don't accumulate errors
        self.angle = 0
        self.scale_factor = 1
        self.placed = False
        self.image = self.orig_image
        self.rect = self.image.get_rect()

    # FD. scaled_size
    # Signature: SCALE_FACTOR -> (int, int)
    def scaled_size(self, scale_factor):
        '''Size of the sprite, before turning it, for a given scale'''
        width, height = self.orig_image.get_size()
        return int(width * scale_factor), int(height * scale_factor)

    # FD. update_image
    # Signature: None -> None
    def update_image(self):
        '''Build the image from the original sprite, keeping the object centered where it was'''
        center = self.rect.center
        image = pygame.transform.scale(self.orig_image, self.scaled_size(self.scale_factor))
        self.image = pygame.transform.rotate(image, -self.angle)  # pygame turns counterclockwise
        self.rect = self.image.get_rect(center=center)

    # FD. turn
    # Signature: DEGREES -> None
    def turn(self, degrees=90):
        '''Turn the object clockwise'''
        self.angle = (self.angle + degrees) % 360
        self.update_image()

    # FD. scale
    # Signature: float -> None
    def scale(self, change):
        '''Grow (change > 0) or shrink (change < 0) the object by a fraction of its size
        Algorithm:
            calculate the new size
            if it is too big and growing, or too small and shrinking, do nothing
            otherwise keep the new scale and rebuild the image
        '''
        new_scale = self.scale_factor * (1 + change)
        width, height = self.scaled_size(new_scale)
        too_big = width > MAX_SIDE and height > MAX_SIDE
        too_small = width < MIN_SIDE and height < MIN_SIDE
        if (too_big and change > 0) or (too_small and change < 0):
            return
        self.scale_factor = new_scale
        self.update_image()

    # FD. follow
    # Signature: (int, int) -> None
    def follow(self, position):
        '''Move to a position, unless the object is already placed'''
        if not self.placed:
            self.rect.center = position

    # FD. draw
    # Signature: pygame.Surface, bool -> None
    def draw(self, surface, is_current):
        '''Draw the object, with a frame around it if it is the current one'''
        surface.blit(self.image, self.rect)
        if is_current:
            pygame.draw.rect(surface, SELECTION_COLOR, self.rect, 1)

    # FD. to_dict
    # Signature: None -> dict
    def to_dict(self):
        '''Describe the object as an element of CONFIG (DD-05)'''
        return {
            "position": self.rect.center,
            "angle": self.angle,
            "img_path": self.sprite_path,
            "object_type": self.object_type,
            "scale_factor": self.scale_factor,
        }


# CDD. CANVAS
# canvas = Canvas()
# interp. the drawing, where:
# - objects: {OBJECT_TYPE name: [CANVAS_OBJECT, ...]}, the objects already placed
# - current: the CANVAS_OBJECT in hand or selected, or None (DD-08)
# - tool: what a click does (DD-07)
# - cursor: position of the mouse on the canvas
# The canvas is the only writer of all of them
class Canvas:
    def __init__(self):
        self.objects = {object_type.name: [] for object_type in OBJECT_TYPES}
        self.current = None
        self.tool = PLACE
        self.cursor = (0, 0)
        self.surface = pygame.Surface(SCREEN)

    # ---------- tools and events ----------

    # FD. pick_sprite
    # Signature: SPRITE_PATH, str -> None
    def pick_sprite(self, sprite_path, object_type):
        '''Take a new object in hand, ready to be placed'''
        self.tool = PLACE
        self.current = CanvasObject(object_type, sprite_path)

    # FD. use_tool
    # Signature: TOOL -> None
    def use_tool(self, tool):
        '''Change the tool. SELECT also lets go of the current object'''
        if tool == SELECT:
            self.current = None
        self.tool = tool

    # FD. move_cursor
    # Signature: (int, int) -> None
    def move_cursor(self, position):
        self.cursor = position

    # FD. click
    # Signature: None -> None
    def click(self):
        '''Apply the current tool at the cursor'''
        if self.tool == SELECT:
            self.select_at_cursor()
        elif self.current is None:
            return
        elif self.tool == MOVE:
            self.current.placed = not self.current.placed
        else:
            self.put_down()

    # FD. put_down
    # Signature: None -> None
    def put_down(self):
        '''Place the object in hand. With STAMP, take a copy of it in hand
        Algorithm:
            add the object to the list of its type
            if the tool is STAMP, the new object in hand has the same type, sprite and angle
            otherwise the hand is empty
        '''
        placed = self.current
        self.objects[placed.object_type].append(placed)
        placed.placed = True
        if self.tool == STAMP:
            self.current = CanvasObject(placed.object_type, placed.sprite_path)
            self.current.turn(placed.angle)
        else:
            self.current = None

    # FD. select_at_cursor
    # Signature: None -> None
    def select_at_cursor(self):
        '''Select the first object under the cursor, or nothing'''
        self.current = None
        for canvas_object in self.all_objects():
            if canvas_object.rect.collidepoint(self.cursor):
                self.current = canvas_object
                return

    # FD. remove_current
    # Signature: None -> None
    def remove_current(self):
        '''Remove the selected object. An object in hand is in no list, so nothing happens to it'''
        for placed_objects in self.objects.values():
            if self.current in placed_objects:
                placed_objects.remove(self.current)
                self.use_tool(SELECT)
                return

    # FD. turn_current
    # Signature: None -> None
    def turn_current(self):
        if self.current is not None:
            self.current.turn()

    # FD. scale_current
    # Signature: float -> None
    def scale_current(self, change):
        if self.current is not None:
            self.current.scale(change)

    # ---------- reading the canvas ----------

    # FD. all_objects
    # Signature: None -> [CANVAS_OBJECT, ...]
    def all_objects(self):
        '''Every placed object, in the order of OBJECT_TYPES'''
        return [canvas_object for placed_objects in self.objects.values() for canvas_object in placed_objects]

    # FD. render
    # Signature: None -> pygame.Surface
    def render(self):
        '''Draw the placed objects, then the current one on top, following the cursor'''
        self.surface.fill(BACKGROUND_COLOR)
        for canvas_object in self.all_objects():
            canvas_object.draw(self.surface, canvas_object is self.current)
        if self.current is not None:
            self.current.follow(self.cursor)
            self.current.draw(self.surface, True)
        return self.surface

    # FD. to_config
    # Signature: None -> CONFIG
    def to_config(self):
        '''Describe the whole canvas as a CONFIG (DD-05)'''
        return {object_type.list_name: [placed.to_dict() for placed in self.objects[object_type.name]]
                for object_type in OBJECT_TYPES}
