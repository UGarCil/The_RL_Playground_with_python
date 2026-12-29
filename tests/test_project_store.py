"""Saving a canvas as a project folder."""
import json

import cv2
import numpy as np
import pytest

from rlpp.config import RESOURCES_PATH
from rlpp.object_types import OBJECT_TYPES
from rlpp.project_store import save_project
from rlpp.sprites import free_name, import_sprite


@pytest.fixture
def save(canvas, tmp_path):
    def _save(folder="project", name="config.json"):
        (tmp_path / folder).mkdir()
        path = save_project(canvas.to_config(), str(tmp_path / folder / name))
        with open(path) as json_file:
            return json.load(json_file)
    return _save


def same_image(path_a, path_b):
    a, b = (cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_UNCHANGED) for path in (path_a, path_b))
    return a.shape == b.shape and (a == b).all()


@pytest.mark.req("R-04")
def test_save_writes_every_object_and_its_sprite(canvas, save, tmp_path):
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
        assert same_image(tmp_path / "project" / saved["img_path"], object_type.default_sprite)


@pytest.mark.req("R-04")
def test_empty_canvas_saves_an_empty_list_per_type(save):
    assert save() == {object_type.list_name: [] for object_type in OBJECT_TYPES}


@pytest.mark.req("R-04")
def test_json_extension_is_added_when_missing(save, tmp_path):
    save(name="game")
    assert (tmp_path / "project" / "game.json").exists()


@pytest.mark.req("R-04")
def test_sprites_with_the_same_filename_stay_different(place, save, tmp_path):
    place("agent", "agents/0.png")
    place("wall", "walls/0.png")
    place("wall", "walls/0.png")
    config = save()
    saved = {o["img_path"] for objects in config.values() for o in objects}
    assert len(saved) == len(list((tmp_path / "project" / "images").iterdir())) == 2
    assert same_image(tmp_path / "project" / config["agents"][0]["img_path"], f"{RESOURCES_PATH}/agents/0.png")
    assert same_image(tmp_path / "project" / config["walls"][0]["img_path"], f"{RESOURCES_PATH}/walls/0.png")


@pytest.mark.req("R-04")
@pytest.mark.parametrize("name,used,expected", [
    ("a.png", set(), "a.png"),
    ("a.png", {"a.png"}, "a_2.png"),
    ("a.png", {"a.png", "a_2.png"}, "a_3.png"),
    ("A.png", {"a.png"}, "A_2.png"),
])
def test_free_name(name, used, expected):
    assert free_name(name, used) == expected


@pytest.mark.req("R-04")
def test_project_folder_can_have_accents(place, save, tmp_path):
    place("agent", "agents/0.png")
    save(folder="José")
    assert (tmp_path / "José" / "images" / "0.png").exists()


@pytest.mark.req("R-04")
def test_saving_a_project_onto_its_own_images_keeps_them(canvas, tmp_path):
    canvas.pick_sprite(f"{RESOURCES_PATH}/agents/0.png", "agent")
    canvas.click()
    path = save_project(canvas.to_config(), str(tmp_path / "config.json"))
    image = tmp_path / "images" / "0.png"
    before = image.read_bytes()
    save_project({"agents": [{"img_path": str(image)}]}, path)
    assert image.read_bytes() == before


@pytest.mark.req("R-01")
@pytest.mark.parametrize("name", ["prey.png", "niño.png"])
def test_importing_an_image_leaves_its_folder_alone(tmp_path, name):
    original = tmp_path / name
    original.write_bytes(open(f"{RESOURCES_PATH}/agents/prey.png", "rb").read())
    copy = import_sprite(str(original))
    assert copy.endswith(name.replace(".", "_32."))
    assert same_image(copy, original)
    assert list(tmp_path.iterdir()) == [original]


@pytest.mark.req("R-01")
def test_importing_something_that_is_not_an_image_says_so(tmp_path):
    fake = tmp_path / "notes.png"
    fake.write_text("hello")
    with pytest.raises(ValueError, match="notes.png"):
        import_sprite(str(fake))
