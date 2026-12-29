"""Saving a canvas as a project folder: config.json and its images. See project_store.md."""
import json
import os

from rlpp.sprites import copy_sprite, free_name

IMAGES_FOLDER = "images"


# FD. name_sprites
# Signature: CONFIG -> {SPRITE_PATH: str}
def name_sprites(config):
    '''Give each different sprite of the CONFIG its own file name
    Algorithm:
        for each list in CONFIG, for each object in the list:
            if its sprite has no name yet, give it the name of its file, or the next one that is free
    '''
    names = {}
    for saved_objects in config.values():
        for saved in saved_objects:
            path = saved["img_path"]
            if path not in names:
                names[path] = free_name(os.path.basename(path), set(names.values()))
    return names


# FD. save_project
# Signature: CONFIG, str -> str
def save_project(config, path):
    '''Save a CONFIG and its images, and return the path of the json file
    Algorithm:
        copy each sprite, with its own name, into the folder "images", next to the json file
        make each object point to its copy as ./images/<name>, so the project folder can be moved
        write the json file
    '''
    if not path.endswith(".json"):
        path += ".json"
    images_folder = os.path.join(os.path.dirname(path), IMAGES_FOLDER)
    os.makedirs(images_folder, exist_ok=True)
    names = name_sprites(config)
    for sprite_path, name in names.items():
        copy_sprite(sprite_path, os.path.join(images_folder, name))
    saved_config = {list_name: [{**saved, "img_path": f"./{IMAGES_FOLDER}/{names[saved['img_path']]}"}
                                for saved in saved_objects]
                    for list_name, saved_objects in config.items()}
    with open(path, "w") as json_file:
        json.dump(saved_config, json_file, indent=4)
    return path
