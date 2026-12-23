"""Reading, resizing and copying the images of the game. The only module that uses OpenCV. See sprites.md."""
import os

import cv2

from rlpp.config import MAX_SIDE, RES


# FD. fit_size
# Signature: int, int -> (int, int)
def fit_size(width, height):
    '''Size at which an image is imported: images MAX_SIDE tall or more become MAX_SIDE wide'''
    if height >= MAX_SIDE:
        return MAX_SIDE, int(MAX_SIDE * height / width)
    return width, height


# FD. import_sprite
# Signature: SPRITE_PATH -> SPRITE_PATH
def import_sprite(path):
    '''Prepare an image chosen by the student, and return the path of the copy to use
    Algorithm:
        read the image
        resize it if it is too big
        save it next to the original, with RES in its name
    '''
    folder, name = os.path.split(path)
    new_path = os.path.join(folder, name.replace(".", f"_{RES}."))
    image = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    height, width = image.shape[:2]
    cv2.imwrite(new_path, cv2.resize(image, fit_size(width, height)))
    return new_path


# FD. copy_sprite
# Signature: SPRITE_PATH, str -> SPRITE_PATH
def copy_sprite(path, folder):
    '''Save a copy of an image in a folder, and return the path of the copy'''
    new_path = os.path.join(folder, os.path.basename(path))
    cv2.imwrite(new_path, cv2.imread(path, cv2.IMREAD_UNCHANGED))
    return new_path
