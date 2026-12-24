"""The rules of the two Snake examples, played without waiting for the brain to learn them."""
import random
import sys
from pathlib import Path

import pytest

EXAMPLES = Path(__file__).parent.parent / "examples"
LEFT, STRAIGHT, RIGHT = [1, 0, 0], [0, 1, 0], [0, 0, 1]
pytestmark = pytest.mark.req("R-12")


@pytest.fixture(params=["snake", "snake_free_space"])
def names(request, monkeypatch):
    """The names defined by the script, before its endless loop. The rules are the same in both examples."""
    pytest.importorskip("torch")
    folder = EXAMPLES / request.param
    monkeypatch.syspath_prepend(str(folder))
    monkeypatch.chdir(folder)  # the script changes the folder; this restores it afterwards
    sys.modules.pop("Model", None)
    random.seed(0)
    script = folder / "rl_output.py"
    names = {"__name__": "snake", "__file__": str(script)}
    exec(compile(script.read_text(encoding="utf-8").partition("while True:")[0], str(script), "exec"), names)
    return names


@pytest.fixture
def snake(names):
    return names["gameManager"].agents[0]


@pytest.fixture
def food(names):
    food = names["gameManager"].foods[0]
    food.set_cell((0, 0))
    return food


def cells(snake):
    return [part.cell for part in snake.body]


def put(names, snake, body, direction):
    """Give the snake a body, from head to tail."""
    snake.body = [names["BodyPart"](cell, 0, names["BODY_SPRITE"], 1) for cell in body]
    snake.direction = direction


def test_grid_fills_the_screen(names):
    assert names["GRID"] == (20, 15)
    corner = names["BodyPart"](names["cell1"], 0, names["BODY_SPRITE"], 1)
    assert (corner.x, corner.y) == (640 - 16, 480 - 16)


def test_snake_starts_with_its_body_behind(snake):
    column, row = snake.body[0].cell
    assert cells(snake) == [(column, row), (column - 1, row), (column - 2, row)]
    assert max(snake.body[0].rect.size) <= 32


@pytest.mark.parametrize("action,head,angle", [(LEFT, (11, 5), 270), (STRAIGHT, (12, 6), 0), (RIGHT, (11, 7), 90)])
def test_every_part_takes_the_cell_of_the_part_ahead(names, snake, food, action, head, angle):
    put(names, snake, [(11, 6), (10, 6), (9, 6)], 0)
    assert snake.play_step(action, food) == (0, False, 0)
    assert cells(snake) == [head, (11, 6), (10, 6)]
    assert snake.body[0].angle == angle


def test_eating_adds_a_part_to_the_tail(names, snake, food):
    put(names, snake, [(11, 6), (10, 6), (9, 6)], 0)
    food.set_cell((12, 6))
    assert snake.play_step(STRAIGHT, food) == (10, False, 1)
    assert cells(snake) == [(12, 6), (11, 6), (10, 6), (9, 6)]


@pytest.mark.parametrize("body,direction", [
    ([(19, 5), (18, 5)], 0), ([(5, 14), (5, 13)], 1), ([(0, 5), (1, 5)], 2), ([(5, 0), (5, 1)], 3)])
def test_every_edge_of_the_grid_kills(names, snake, food, body, direction):
    put(names, snake, body, direction)
    assert snake.play_step(STRAIGHT, food) == (-10, True, 0)
    assert cells(snake) == body


def test_the_body_kills_but_the_cell_the_tail_leaves_is_safe(names, snake, food):
    square = [(5, 5), (5, 6), (6, 6), (6, 5)]  # going up, with the tail to the right of the head
    put(names, snake, square, 3)
    assert snake.play_step(RIGHT, food)[1] is False
    put(names, snake, square + [(7, 5)], 3)
    assert snake.play_step(RIGHT, food)[1] is True


def test_a_snake_that_never_eats_dies_of_hunger(snake, food):
    snake.hunger = 100 * len(snake.body)
    assert snake.play_step(STRAIGHT, food) == (-10, True, 0)


@pytest.mark.parametrize("direction", range(4))
def test_senses_are_seen_from_the_point_of_view_of_the_snake(names, snake, food, direction):
    dx, dy = names["DIRECTIONS"][direction]
    put(names, snake, [(10, 7), (10 - dx, 7 - dy)], direction)
    for turn, seen in enumerate([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]):  # ahead, right, behind, left
        fx, fy = names["DIRECTIONS"][(direction + turn) % 4]
        food.set_cell((10 + 3 * fx, 7 + 3 * fy))
        assert list(snake.get_state(food))[:7] == [0, 0, 0] + seen


def test_dangers_are_left_ahead_and_right(names, snake):
    put(names, snake, [(0, 0), (1, 0)], 2)  # going left into the top left corner
    assert snake.get_dangers() == [0, 1, 1]


def test_new_food_never_lands_on_the_snake(names, snake, food):
    everywhere = [(c, r) for c in range(20) for r in range(15)]
    put(names, snake, [cell for cell in everywhere if cell != (4, 4)], 0)
    names["gameManager"].place_food(food)
    assert food.cell == (4, 4)
    put(names, snake, everywhere, 0)
    names["gameManager"].place_food(food)  # nowhere to go: it stays, without errors


def test_a_new_game_keeps_the_brain(names, snake):
    game, brain = names["gameManager"], snake.model
    for _ in range(400):
        game.update()
    assert game.n_games >= 1
    assert game.agents == [snake] and snake.model is brain
    assert snake.n_games == game.n_games


def test_state_has_the_size_the_brain_expects(names, snake, food):
    assert len(snake.get_state(food)) == names["WORLD_STATES"]


@pytest.mark.parametrize("names", ["snake_free_space"], indirect=True)
class TestFreeSpace:
    def test_nothing_is_blocked_in_an_open_field(self, snake):
        assert snake.get_free_space() == [1, 1, 1]

    def test_no_space_where_the_snake_would_die(self, names, snake):
        put(names, snake, [(0, 0), (1, 0)], 2)
        assert snake.get_free_space() == [1, 0, 0]

    def test_a_pocket_made_by_the_body_is_small(self, names, snake):
        # going left along the top edge, into a pocket of 4 cells closed by the body
        #   . . H o      H head, o body, t tail
        #   . . o o
        #   o o o        the pocket is the 4 dots
        #   o t
        body = [(2, 0), (3, 0), (3, 1), (2, 1), (2, 2), (1, 2), (0, 2), (0, 3), (1, 3)]
        put(names, snake, body, 2)
        assert snake.count_reachable((1, 0)) == 4
        assert snake.get_free_space() == [0, 4 / (300 - len(body) + 1), 0]

    def test_the_cell_the_tail_leaves_is_a_way_out(self, names, snake):
        square = [(5, 5), (5, 6), (6, 6), (6, 5)]
        put(names, snake, square, 3)
        assert snake.get_free_space() == [1, 1, 1]
