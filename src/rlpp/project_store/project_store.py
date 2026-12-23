"""Saving a canvas as a project folder: config.json and its images. See project_store.md."""
import json
import os

from rlpp.sprites import copy_sprite

IMAGES_FOLDER = "images"


# FD. collect_sprites
# Signature: CONFIG, str -> {SPRITE_PATH: SPRITE_PATH}
def collect_sprites(config, folder):
    '''Copy each different sprite of the CONFIG once, and return where each copy is
    Algorithm:
        for each list in CONFIG, for each object in the list:
            if its sprite was not copied yet, copy it
    '''
    copies = {}
    for saved_objects in config.values():
        for saved in saved_objects:
            path = saved["img_path"]
            if path not in copies:
                copies[path] = copy_sprite(path, folder)
    return copies


# FD. save_project
# Signature: CONFIG, str -> str
def save_project(config, path):
    '''Save a CONFIG and its images, and return the path of the json file
    Algorithm:
        copy the sprites into the folder "images", next to the json file
        make each object point to the copy of its sprite
        write the json file
    '''
    if not path.endswith(".json"):
        path += ".json"
    images_folder = os.path.join(os.path.dirname(path), IMAGES_FOLDER)
    os.makedirs(images_folder, exist_ok=True)
    copies = collect_sprites(config, images_folder)
    saved_config = {list_name: [{**saved, "img_path": copies[saved["img_path"]]} for saved in saved_objects]
                    for list_name, saved_objects in config.items()}
    with open(path, "w") as json_file:
        json.dump(saved_config, json_file, indent=4)
    return path
