"""The canvas: placing, transforming, selecting, copying and removing objects."""
import pygame
import pytest

from rlpp.canvas import MOVE, SELECT, STAMP
from rlpp.config import RESOURCES_PATH
from rlpp.object_types import OBJECT_TYPES

WALL = "walls/wall_0.png"


@pytest.mark.req("R-01")
@pytest.mark.parametrize("object_type", OBJECT_TYPES, ids=lambda t: t.name)
def test_placed_object_joins_the_list_of_its_type(canvas, object_type):
    canvas.pick_sprite(object_type.default_sprite, object_type.name)
    placed = canvas.current
    canvas.click()
    assert canvas.objects[object_type.name] == [placed]
    assert canvas.all_objects() == [placed]
    assert canvas.current is None


@pytest.mark.req("R-02")
@pytest.mark.parametrize("scrolls", [60, -60])
def test_scale_is_what_the_screen_shows_and_has_limits(place, scrolls):
    placed = place("agent", "agents/car_1.png", scrolls=scrolls)
    assert placed.image.get_size() == placed.scaled_size(placed.scale_factor)
    assert 0 < min(placed.image.get_size()) <= 512


@pytest.mark.req("R-02")
def test_four_quarter_turns_restore_the_sprite(place):
    start = place("agent", "agents/car_1.png")
    turned = place("agent", "agents/car_1.png", turns=4)
    assert turned.angle == 0
    assert pygame.image.tobytes(turned.image, "RGBA") == pygame.image.tobytes(start.image, "RGBA")


@pytest.mark.req("R-03")
def test_select_then_trash_removes_only_that_object(canvas, place):
    keep = place("wall", WALL, pos=(50, 50))
    place("wall", WALL, pos=(300, 300))
    canvas.use_tool(SELECT)
    canvas.click()
    canvas.remove_current()
    assert canvas.all_objects() == [keep]
    assert canvas.current is None


@pytest.mark.req("R-03")
def test_move_picks_up_and_puts_down_a_selected_object(canvas, place):
    placed = place("wall", WALL, pos=(50, 50))
    canvas.use_tool(SELECT)
    canvas.click()
    canvas.use_tool(MOVE)
    for position, expected in [((50, 50), (50, 50)), ((200, 100), (200, 100))]:
        canvas.move_cursor(position)
        canvas.render()
        canvas.click()
        assert placed.rect.center == expected
    canvas.move_cursor((400, 400))
    canvas.render()
    assert placed.rect.center == (200, 100)
    assert canvas.all_objects() == [placed]


@pytest.mark.req("R-03")
@pytest.mark.parametrize("tool", [SELECT, STAMP, MOVE])
def test_tools_do_nothing_on_an_empty_canvas(canvas, tool):
    canvas.use_tool(tool)
    canvas.click()
    canvas.turn_current()
    canvas.scale_current(0.1)
    canvas.remove_current()
    assert canvas.all_objects() == [] and canvas.current is None


@pytest.mark.req("R-03")
@pytest.mark.xfail(strict=True, reason="known bug: stamping a selected object adds it twice (RLPP-04)")
def test_stamping_a_selected_object_does_not_duplicate_it(canvas, place):
    placed = place("wall", WALL, pos=(50, 50))
    canvas.use_tool(SELECT)
    canvas.click()
    canvas.use_tool(STAMP)
    canvas.click()
    assert sum(other is placed for other in canvas.all_objects()) == 1


@pytest.mark.req("R-03")
@pytest.mark.xfail(strict=True, reason="known bug: stamped copies lose the scale (RLPP-04)")
def test_stamped_copy_keeps_angle_and_scale(canvas):
    canvas.pick_sprite(f"{RESOURCES_PATH}/{WALL}", "wall")
    canvas.use_tool(STAMP)
    canvas.scale_current(0.1)
    canvas.turn_current()
    first = canvas.current
    canvas.click()
    assert (canvas.current.angle, canvas.current.scale_factor) == (first.angle, first.scale_factor)
