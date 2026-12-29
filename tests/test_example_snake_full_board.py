"""What is new in examples/snake_full_board: school, the way out, the safety rule, and winning."""
import random
import sys
from pathlib import Path

import numpy as np
import pytest

SNAKE = Path(__file__).parent.parent / "examples" / "snake_full_board"
LEFT, STRAIGHT, RIGHT = [1, 0, 0], [0, 1, 0], [0, 0, 1]
pytestmark = pytest.mark.req("R-12")


@pytest.fixture
def names(monkeypatch):
    """The names defined by the script, before its endless loop."""
    pytest.importorskip("torch")
    monkeypatch.syspath_prepend(str(SNAKE))
    monkeypatch.chdir(SNAKE)
    sys.modules.pop("Model", None)
    random.seed(0)
    script = SNAKE / "rl_output.py"
    names = {"__name__": "snake", "__file__": str(script)}
    exec(compile(script.read_text(encoding="utf-8").partition("while True:")[0], str(script), "exec"), names)
    names["WIN_PAUSE"] = 0
    yield names
    sys.modules.pop("Model", None)


@pytest.fixture
def snake(names):
    return names["gameManager"].agents[0]


@pytest.fixture
def food(names):
    return names["gameManager"].foods[0]


def put(names, snake, body, direction, grid=(8, 6)):
    """Give the snake a body, from head to tail."""
    snake.grid = grid
    snake.body = [names["BodyPart"](cell, 0, names["BODY_SPRITE"], 1) for cell in body]
    snake.direction = direction


def loop(columns, rows):
    """Every cell of a grid, in an order that ends next to where it began."""
    cells = [(0, r) for r in range(rows)]
    for r in range(rows - 1, -1, -1):
        row = [(c, r) for c in range(1, columns)]
        cells += row if (rows - 1 - r) % 2 == 0 else row[::-1]
    return cells


def test_state_has_the_size_the_brain_expects(names, snake, food):
    assert len(snake.get_state(food)) == names["WORLD_STATES"] == 13


def test_it_starts_in_school_and_food_stays_inside(names, snake, food):
    assert snake.in_school() and snake.grid == (8, 6)
    for _ in range(50):
        names["gameManager"].place_food(food)
        assert names["is_inside"](food.cell, (8, 6))


def test_the_edge_of_school_kills(names, snake, food):
    put(names, snake, [(7, 2), (6, 2)], 0)
    food.set_cell((0, 0))
    assert snake.play_step(STRAIGHT, food) == (-10, True, 0)


def test_it_leaves_school_when_a_game_ends_not_in_the_middle(names, snake):
    snake.n_moves = names["SCHOOL_MOVES"]
    assert snake.grid == (8, 6)
    names["gameManager"].reset()
    assert snake.grid == names["GRID"] == (20, 15)
    assert snake.body[0].cell == (10, 7)


def test_it_stops_learning_after_school(names, snake):
    game = names["gameManager"]
    snake.n_moves = names["SCHOOL_MOVES"]
    game.reset()
    for _ in range(200):
        game.update()
    assert snake.trainer.n_steps == 0


def test_a_pocket_has_no_way_out(names, snake, food):
    #   . . H o      H head, o body, t tail. The pocket is the 4 dots
    #   . . o o
    #   o o o
    #   o t
    put(names, snake, [(2, 0), (3, 0), (3, 1), (2, 1), (2, 2), (1, 2), (0, 2), (0, 3), (1, 3), (2, 3), (2, 4)], 2)
    food.set_cell((7, 5))
    space, way_out = snake.look_ahead(2, food)
    assert (space, way_out) == (4 / (48 - 11 + 1), 0)


def test_in_the_open_there_is_a_way_out(names, snake, food):
    put(names, snake, [(4, 3), (3, 3), (2, 3)], 0)
    food.set_cell((0, 0))
    assert [snake.look_ahead(d, food) for d in (3, 0, 1)] == [(1, 1)] * 3


def test_following_the_tail_is_a_way_out(names, snake, food):
    put(names, snake, [(0, 0), (0, 1), (1, 1), (1, 0)], 3)
    food.set_cell((5, 5))
    assert snake.look_ahead(0, food)[1] == 1


def state(dangers, space, ways_out):
    return np.array(dangers + [0, 0, 0, 0] + space + ways_out, dtype=float)


@pytest.mark.parametrize("dangers,space,ways_out,expected", [
    ([0, 0, 1], [.2, .9, 0], [1, 0, 0], [0]),      # keeps the way out, even with less space
    ([0, 0, 0], [.2, .9, .5], [0, 0, 0], [1]),     # no way out: the most space
    ([1, 1, 1], [0, 0, 0], [0, 0, 0], [0, 1, 2]),  # nothing can save it
])
def test_the_safety_rule(snake, dangers, space, ways_out, expected):
    assert snake.get_safe_actions(state(dangers, space, ways_out)) == expected


def test_the_brain_only_chooses_safe_moves(snake):
    only_right = state([0, 0, 0], [.5, .5, .5], [0, 0, 1])
    for n_moves in (0, 100_000):  # exploring, and playing seriously
        snake.n_moves = n_moves
        assert all(snake.get_action(only_right) == RIGHT for _ in range(20))


def test_randomness(names, snake):
    snake.hunger = 0
    snake.n_moves = 0
    assert snake.get_epsilon() == 1
    snake.n_moves = names["SCHOOL_MOVES"]
    assert snake.get_epsilon() == 0
    snake.hunger = 48 * 2 * 3
    assert snake.get_epsilon() == pytest.approx(0.2)
    snake.hunger = 48 * 1000
    assert snake.get_epsilon() == 0.5


@pytest.mark.parametrize("grid", [(8, 6), (20, 15)])
def test_filling_the_board_wins(names, snake, food, grid):
    cells = loop(*grid)
    assert len(set(cells)) == grid[0] * grid[1]
    if grid == (20, 15):
        snake.n_moves = names["SCHOOL_MOVES"]
    # the last free cell is a corner, next to the head, and it has the food
    put(names, snake, cells[1:], 3, grid)
    food.set_cell(cells[0])
    assert snake.look_ahead(3, food)[1] == 1
    reward, done, _ = snake.play_step(STRAIGHT, food)
    assert (reward, done, snake.hasWon, snake.isDead) == (10, True, True, False)
    assert len(snake.body) == grid[0] * grid[1]
    game = names["gameManager"]
    game.finish_game()
    assert game.last_filled == 1
    assert game.n_wins == (1 if grid == (20, 15) else 0)
    game.reset()
    assert not snake.hasWon and len(snake.body) == 3


def test_a_new_game_keeps_the_brain(names, snake):
    game, brain = names["gameManager"], snake.model
    for _ in range(200):
        game.update()
    snake.hunger = names["SCHOOL_PATIENCE"]  # it starves in the next move, unless it eats
    game.foods[0].set_cell((0, 0) if snake.body[0].cell[0] > 3 else (7, 5))
    game.update()
    assert game.n_games >= 1 and snake.n_games == game.n_games
    assert snake.model is brain and snake.trainer.n_steps > 0
