"""Saving a canvas as a project folder."""
import json

import cv2
import pytest

from rlpp.config import RESOURCES_PATH
from rlpp.object_types import OBJECT_TYPES
from rlpp.project_store import save_project
from rlpp.sprites import import_sprite


@pytest.fixture
def save(canvas, tmp_path):
    def _save(folder="project", name="config.json"):
        (tmp_path / folder).mkdir()
        path = save_project(canvas.to_config(), str(tmp_path / folder / name))
        with open(path) as json_file:
            return json.load(json_file)
    return _save


def same_image(path_a, path_b):
    a, b = cv2.imread(path_a, cv2.IMREAD_UNCHANGED), cv2.imread(path_b, cv2.IMREAD_UNCHANGED)
    return a.shape == b.shape and (a == b).all()


@pytest.mark.req("R-04")
def test_save_writes_every_object_and_its_sprite(canvas, save):
    for i, object_type in enumerate(OBJECT_TYPES):
        canvas.pick_sprite(object_type.default_sprite, object_type.name)
        for _ in range(i):
            canvas.turn_current()
        canvas.move_cursor((100 * i, 50))
        canvas.render()
        canvas.click()
    config = save()
    for i, object_type in enumerate(OBJECT_TYPES):
        [saved] = config[object_type.list_name]
        assert (saved["object_type"], saved["position"], saved["angle"]) == (object_type.name, [100 * i, 50], 90 * i)
        assert same_image(saved["img_path"], object_type.default_sprite)


@pytest.mark.req("R-04")
def test_empty_canvas_saves_an_empty_list_per_type(save):
    assert save() == {object_type.list_name: [] for object_type in OBJECT_TYPES}


@pytest.mark.req("R-04")
def test_json_extension_is_added_when_missing(save, tmp_path):
    save(name="game")
    assert (tmp_path / "project" / "game.json").exists()


@pytest.mark.req("R-04")
@pytest.mark.xfail(strict=True, reason="known bug: sprites with the same filename overwrite each other (RLPP-03)")
def test_sprites_with_the_same_filename_stay_different(place, save):
    place("agent", "agents/0.png")
    place("wall", "walls/0.png")
    config = save()
    assert same_image(config["agents"][0]["img_path"], f"{RESOURCES_PATH}/agents/0.png")
    assert same_image(config["walls"][0]["img_path"], f"{RESOURCES_PATH}/walls/0.png")


@pytest.mark.req("R-04")
@pytest.mark.xfail(strict=True, reason="known bug: images can't be saved in a folder with accents (RLPP-03)")
def test_project_folder_can_have_accents(place, save, tmp_path):
    place("agent", "agents/0.png")
    save(folder="José")
    assert (tmp_path / "José" / "images" / "0.png").exists()


@pytest.mark.req("R-01")
def test_imported_image_is_a_copy_next_to_the_original(tmp_path):
    original = tmp_path / "prey.png"
    original.write_bytes(open(f"{RESOURCES_PATH}/agents/prey.png", "rb").read())
    copy = import_sprite(str(original))
    assert copy == str(tmp_path / "prey_32.png")
    assert same_image(copy, str(original))
