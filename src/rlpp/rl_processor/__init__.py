"""Kept for the book (R-10): from rlpp.rl_processor import map_json"""
from rlpp.exporter import RL, export

__all__ = ["map_json"]


# FD. map_json
# Signature: str -> None
def map_json(path):
    '''Write rl_output.py and Model.py, a script with agents that learn, next to a config.json file'''
    export(path, RL)
