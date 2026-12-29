"""Kept for the book (R-10): from rlpp.processor import map_json"""
from rlpp.exporter import REGULAR, export

__all__ = ["map_json"]


# FD. map_json
# Signature: str -> None
def map_json(path):
    '''Write output.py, a regular pygame script, next to a config.json file'''
    export(path, REGULAR)
