"""The Snake with a language model: how it describes what it feels, and that its answers move it."""
import sys
from pathlib import Path

import pytest

from rlpp.exporter.exporter import read_template

FOLDER = Path(__file__).parent.parent / "examples" / "snake_llm"
pytestmark = pytest.mark.req("G-05")


@pytest.fixture
def names(monkeypatch, lm_studio):
    monkeypatch.syspath_prepend(str(FOLDER))
    monkeypatch.chdir(FOLDER)
    sys.modules.pop("Brain", None)
    script = FOLDER / "llm_output.py"
    names = {"__name__": "snake", "__file__": str(script)}
    exec(compile(script.read_text(encoding="utf-8").partition("while True:")[0], str(script), "exec"), names)
    lm_studio.connect()
    return names


def put(names, body, direction, food):
    game = names["gameManager"]
    [snake] = game.agents
    snake.body = [names["BodyPart"](cell, 0, names["BODY_SPRITE"], 1) for cell in body]
    snake.direction = direction
    game.foods[0].set_cell(food)
    return snake, game.foods[0]


@pytest.mark.parametrize("body,direction,food,danger,safe,side", [
    ([(5, 5), (4, 5)], 0, (8, 5), "none", "LEFT, STRAIGHT, RIGHT", "ahead"),
    ([(5, 5), (4, 5)], 0, (3, 2), "none", "LEFT, STRAIGHT, RIGHT", "behind you and to the left"),
    ([(19, 0), (18, 0)], 0, (5, 7), "LEFT, STRAIGHT", "RIGHT", "to the right and behind you"),
    ([(0, 0), (0, 1), (1, 1), (1, 0), (2, 0)], 3, (0, 9), "LEFT, STRAIGHT, RIGHT", "none", "behind you")])
def test_the_state_says_what_the_snake_feels(names, body, direction, food, danger, safe, side):
    snake, food = put(names, body, direction, food)
    assert snake.get_state(food) == {"danger": danger, "safe moves": safe, "the food is": side}


def test_the_snake_goes_where_the_model_says_and_eats(names, lm_studio):
    snake, _ = put(names, [(5, 5), (4, 5)], 0, (5, 6))  # the fake model always answers RIGHT
    names["gameManager"].update()
    assert [part.cell for part in snake.body] == [(5, 6), (5, 5), (4, 5)]
    assert names["gameManager"].score == 1
    assert "the food is: to the right" in lm_studio.questions[0]["messages"][1]["content"]


def test_its_brain_is_the_exported_one():
    assert (FOLDER / "Brain.py").read_text(encoding="utf-8") == read_template("llm_brain.txt")
