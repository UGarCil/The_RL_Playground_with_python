"""The canvas: placing, selecting, transforming, removing and saving objects."""
import json

import cv2
import pytest

from rlpp import constants

TYPES = [("agent", "agents", "agents/agent_0.png"), ("wall", "walls", "walls/wall_0.png"),
         ("enemy", "enemies", "enemies/enemy_0.png"), ("food", "foods", "food/food_1.png")]


@pytest.fixture
def save(manager, tmp_path, monkeypatch):
    """Save through the real export_JSON, answering its dialogs."""
    target = tmp_path / "project" / "config.json"
    target.parent.mkdir()
    monkeypatch.setattr(constants.QFileDialog, "getSaveFileName", lambda *a, **k: (str(target), ""))
    monkeypatch.setattr(constants.QMessageBox, "information", lambda *a, **k: None)

    def _save():
        manager.export_JSON()
        return json.loads(target.read_text())
    return _save


@pytest.mark.req("R-01")
@pytest.mark.parametrize("object_type,list_name,sprite", TYPES)
def test_placed_object_joins_the_list_of_its_type(manager, place, object_type, list_name, sprite):
    go = place(object_type, sprite)
    sizes = {name: len(objects) for name, objects in zip(manager.list_names, manager.gameObjects)}
    assert getattr(manager, list_name) == [go]
    assert sum(sizes.values()) == 1


@pytest.mark.req("R-02")
def test_scale_is_what_the_screen_shows(place):
    go = place("agent", "agents/car_1.png", scrolls=60)
    w, h = go.orig_image.get_size()
    assert go.image.get_size() == (int(w * go.scaleFactor), int(h * go.scaleFactor))
    assert min(go.image.get_size()) <= 512


@pytest.mark.req("R-02")
def test_four_quarter_turns_restore_the_sprite(place):
    start = place("agent", "agents/car_1.png")
    turned = place("agent", "agents/car_1.png", turns=4)
    to_bytes = constants.pygame.image.tobytes
    assert turned.angle == 0
    assert to_bytes(turned.image, "RGBA") == to_bytes(start.image, "RGBA")


@pytest.mark.req("R-03")
def test_select_then_trash_removes_only_that_object(manager, place):
    keep = place("wall", "walls/wall_0.png", pos=(50, 50))
    place("wall", "walls/wall_0.png", pos=(300, 300))
    constants.cursor_settings["POS"] = (300, 300)
    manager.getObjectClicked()
    manager.remove_current_gameObject()
    assert manager.walls == [keep]


@pytest.mark.req("R-04")
def test_save_writes_every_object_and_its_sprite(place, save, tmp_path):
    for i, (object_type, _, sprite) in enumerate(TYPES):
        place(object_type, sprite, pos=(100 * i, 50), turns=i)
    config = save()
    for i, (object_type, list_name, sprite) in enumerate(TYPES):
        [saved] = config[list_name]
        assert (saved["object_type"], saved["position"], saved["angle"]) == (object_type, [100 * i, 50], 90 * i)
        assert (tmp_path / "project" / "images" / sprite.split("/")[1]).exists()


@pytest.mark.req("R-04")
@pytest.mark.xfail(strict=True, reason="known bug: sprites with the same filename overwrite each other (RLPP-03)")
def test_sprites_with_the_same_filename_stay_different(place, save):
    originals = [f"{constants.RESOURCES_PATH}/{s}" for s in ("agents/0.png", "walls/0.png")]
    place("agent", "agents/0.png")
    place("wall", "walls/0.png")
    config = save()
    saved = [config["agents"][0]["img_path"], config["walls"][0]["img_path"]]
    for before, after in zip(originals, saved):
        a, b = cv2.imread(before, cv2.IMREAD_UNCHANGED), cv2.imread(after, cv2.IMREAD_UNCHANGED)
        assert a.shape == b.shape and (a == b).all()


@pytest.mark.req("R-01")
def test_main_window_opens_with_a_tab_per_type(qt_app):
    from rlpp.rlpp_designer import PygameEmbed
    window = PygameEmbed()
    tabs = window.mainUI.tabWidget
    assert [tabs.tabText(i) for i in range(tabs.count())] == ["Agents", "Walls", "Enemies", "Food"]
    window.timer.stop()
    window.close()


@pytest.fixture
def stamp(manager):
    """Click the canvas once with the Stamp tool active."""
    def _stamp():
        constants.cursor_settings["MODE"] = "STAMP"
        manager.processCurrentObject()
    return _stamp


@pytest.mark.req("R-03")
@pytest.mark.xfail(strict=True, reason="known bug: stamping a selected object adds it twice (RLPP-04)")
def test_stamping_a_selected_object_does_not_duplicate_it(manager, place, stamp):
    placed = place("wall", "walls/wall_0.png", pos=(50, 50))
    constants.cursor_settings["POS"] = (50, 50)
    manager.getObjectClicked()
    stamp()
    assert sum(go is placed for go in manager.walls) == 1


@pytest.mark.req("R-03")
@pytest.mark.xfail(strict=True, reason="known bug: stamped copies lose the scale (RLPP-04)")
def test_stamped_copy_keeps_angle_and_scale(manager, stamp):
    manager.create_new_gameObject(f"{constants.RESOURCES_PATH}/walls/wall_0.png", "wall")
    first = manager.current_go
    first.scale(0.1)
    first.turnClockwise()
    stamp()
    copy = manager.current_go
    assert (copy.angle, copy.scaleFactor) == (first.angle, first.scaleFactor)
