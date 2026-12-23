"""The kinds of object a game can have (DD-01). See object_types.md."""
import os
from dataclasses import dataclass

from rlpp.config import RESOURCES_PATH


# CDD. OBJECT_TYPE
# object_type = ObjectType(name, list_name, class_name, tab_title, tab_position, default_sprite, is_kept)
# interp. the role of an object in the game, where:
# - name: how config.json and the exported script call it
# - list_name: the list that holds these objects, in config.json and in the GameManager
# - class_name: its class in the exported script
# - tab_title, tab_position: its tab in the designer
# - default_sprite: the first sprite offered in its tab
# - is_kept: True if it survives the reset of a game, False if it is built again
@dataclass(frozen=True)
class ObjectType:
    name: str
    list_name: str
    class_name: str
    tab_title: str
    tab_position: int
    default_sprite: str
    is_kept: bool


# DD. OBJECT_TYPES
# object_types = (OBJECT_TYPE, ...)
# interp. every type. The order is the one of config.json, and the order of drawing (the last is on top)
OBJECT_TYPES = (
    ObjectType("wall", "walls", "Wall", "Walls", 1, os.path.join(RESOURCES_PATH, "walls", "wall_0.png"), False),
    ObjectType("agent", "agents", "Agent", "Agents", 0, os.path.join(RESOURCES_PATH, "agents", "agent_0.png"), True),
    ObjectType("food", "foods", "Food", "Food", 3, os.path.join(RESOURCES_PATH, "food", "food_1.png"), False),
    ObjectType("enemy", "enemies", "Enemy", "Enemies", 2, os.path.join(RESOURCES_PATH, "enemies", "enemy_0.png"), True),
)


# FD. types_by_tab
# Signature: None -> [OBJECT_TYPE, ...]
def types_by_tab():
    '''Sort the types in the order of their tabs in the designer'''
    return sorted(OBJECT_TYPES, key=lambda object_type: object_type.tab_position)


# FD. type_of_list
# Signature: str -> OBJECT_TYPE | None
def type_of_list(list_name):
    '''Find the type of the objects in a list of config.json
    Algorithm:
        for each OBJECT_TYPE in OBJECT_TYPES:
            if its list name is part of list_name (so "my_walls" holds walls), return it
        return None if there is no match
    '''
    for object_type in OBJECT_TYPES:
        if object_type.list_name in list_name:
            return object_type
    return None
