"""Reading, resizing and copying the images of the game. The only module that uses OpenCV. See sprites.md."""
import atexit
import os
import shutil
import tempfile

import cv2
import numpy as np

from rlpp.config import MAX_SIDE, RES


# FD. fit_size
# Signature: int, int -> (int, int)
def fit_size(width, height):
    '''Size at which an image is imported: images MAX_SIDE tall or more become MAX_SIDE wide'''
    if height >= MAX_SIDE:
        return MAX_SIDE, int(MAX_SIDE * height / width)
    return width, height


# FD. read_image
# Signature: SPRITE_PATH -> numpy array
def read_image(path):
    '''Read an image. cv2.imread can't open paths with accents on Windows, so numpy reads the file'''
    image = cv2.imdecode(np.fromfile(path, dtype=np.uint8), cv2.IMREAD_UNCHANGED)
    if image is None:
        raise ValueError(f"This file is not an image that can be used: {path}")
    return image


# FD. write_image
# Signature: numpy array, SPRITE_PATH -> None
def write_image(image, path):
    '''Write an image, in the format given by the extension of its path'''
    _, data = cv2.imencode(os.path.splitext(path)[1], image)
    data.tofile(path)


# FD. import_sprite
# Signature: SPRITE_PATH -> SPRITE_PATH
def import_sprite(path):
    '''Prepare an image chosen by the student, and return the path of the copy to use
    Algorithm:
        read the image, and resize it if it is too big
        save it, with RES in its name, in a new temporary folder that is removed when the program ends
    The folder of the student is not touched. The project gets its own copy when it is saved
    '''
    folder = tempfile.mkdtemp(prefix="rlpp_")
    atexit.register(shutil.rmtree, folder, ignore_errors=True)
    new_path = os.path.join(folder, os.path.basename(path).replace(".", f"_{RES}."))
    image = read_image(path)
    height, width = image.shape[:2]
    write_image(cv2.resize(image, fit_size(width, height)), new_path)
    return new_path


# FD. free_name
# Signature: str, {str, ...} -> str
def free_name(name, used_names):
    '''The name of a file, with a number added if it is already used: ship.png, ship_2.png, ship_3.png...
    Upper and lower case count as the same name, as they do on Windows
    '''
    stem, extension = os.path.splitext(name)
    used = {used_name.lower() for used_name in used_names}
    number = 1
    while name.lower() in used:
        number += 1
        name = f"{stem}_{number}{extension}"
    return name


# FD. copy_sprite
# Signature: SPRITE_PATH, SPRITE_PATH -> None
def copy_sprite(path, new_path):
    '''Copy an image exactly as it is'''
    if not (os.path.exists(new_path) and os.path.samefile(path, new_path)):
        shutil.copyfile(path, new_path)
