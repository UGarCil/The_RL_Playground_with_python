"""The rules of examples/breakout, played without waiting for the brain to learn them."""
import math
import random
import sys
from pathlib import Path

import pytest

BREAKOUT = Path(__file__).parent.parent / "examples" / "breakout"
LEFT, STAY, RIGHT = [1, 0, 0], [0, 1, 0], [0, 0, 1]
pytestmark = pytest.mark.req("G-03")


@pytest.fixture
def names(monkeypatch):
    """The names defined by the script, before its endless loop."""
    pytest.importorskip("torch")
    monkeypatch.syspath_prepend(str(BREAKOUT))
    monkeypatch.chdir(BREAKOUT)
    sys.modules.pop("Model", None)
    random.seed(0)
    script = BREAKOUT / "rl_output.py"
    names = {"__name__": "breakout", "__file__": str(script)}
    exec(compile(script.read_text(encoding="utf-8").partition("while True:")[0], str(script), "exec"), names)
    yield names
    sys.modules.pop("Model", None)


@pytest.fixture
def game(names):
    return names["gameManager"]


@pytest.fixture
def paddle(game):
    return game.agents[0]


@pytest.fixture
def ball(game):
    return game.ball


def send(ball, x, y, degrees):
    ball.x, ball.y = x, y
    ball.set_direction(degrees)


def follow(ball, paddle):
    """A paddle that goes where the ball is."""
    gap = ball.x - paddle.x
    return LEFT if gap < -8 else RIGHT if gap > 8 else STAY


# ---- BLOCKS, ROWS AND THE GRID

def test_the_blocks_decide_the_width_of_the_screen(names, game):
    for row in game.grid:
        assert row[0].rect.left == 0
        assert row[-1].rect.right == names["SCREEN"][0] == 640
        assert all(a.rect.right == b.rect.left for a, b in zip(row, row[1:]))


def test_a_block_knows_its_place(game):
    for r, row in enumerate(game.grid):
        for c, block in enumerate(row):
            assert (block.row, block.column) == (r, c)


def test_the_color_is_the_strength_until_it_breaks(names, game):
    block = game.grid[0][0]
    colors = []
    while not block.is_broken():
        colors.append(names["BLOCK_IMAGES"].index(block.orig_image) + 1)
        assert colors[-1] == block.strength
        block.take_hit()
    assert colors == [4, 3, 2, 1]


def test_a_broken_block_keeps_its_place_but_nothing_touches_it(names, game, paddle, ball):
    block = game.grid[3][5]
    block.take_hit()
    assert block.is_broken() and game.grid[3][5] is block
    assert block not in names["standing_blocks"](game.grid)
    send(ball, block.x, block.rect.bottom + 5, 0)
    assert game.move_ball(paddle) == []


# ---- THE BALL

def test_the_ball_is_a_circle(ball, names):
    rect = names["pygame"].Rect(100, 100, 50, 20)
    r = ball.radius
    for x, y, touching in [
        (125, 100 - r + .1, True), (125, 100 - r - .1, False),      # above
        (100 - r + .1, 110, True), (100 - r - .1, 110, False),      # to the left
        (100 - r * .8, 100 - r * .8, False),                        # its square would touch the corner
        (100 - r * .7, 100 - r * .7, True)]:
        ball.x, ball.y = x, y
        assert ball.is_touching(rect) == touching


def test_the_speed_never_changes(names, game, paddle, ball):
    for _ in range(3000):
        paddle.play_step(follow(ball, paddle))
        game.move_ball(paddle)
        assert math.hypot(ball.dx, ball.dy) == pytest.approx(names["BALL_SPEED"])


def test_one_hit_from_below(game, paddle, ball):
    block = game.grid[3][5]
    send(ball, block.x, block.rect.bottom + ball.radius + 1, 0)
    assert game.move_ball(paddle) == ["block"]
    assert block.strength == 0
    assert ball.dy > 0


def test_a_hit_on_the_side_changes_dx(game, paddle, ball):
    for block in game.grid[3][:5]:
        block.strength = 0
    block = game.grid[3][5]
    send(ball, block.rect.left - ball.radius - 1, block.rect.bottom - 5, 90)
    assert game.move_ball(paddle) == ["block"]
    assert ball.dx < 0


def test_between_two_blocks_only_one_is_hit_and_the_ball_does_not_go_through(game, paddle, ball):
    left, right = game.grid[3][4], game.grid[3][5]
    send(ball, left.rect.right, left.rect.bottom + ball.radius + 1, 0)
    assert game.move_ball(paddle) == ["block"]
    assert {left.strength, right.strength} == {0, 1}
    assert ball.dy > 0


@pytest.mark.parametrize("x,y,degrees", [(8, 300, 300), (632, 300, 60), (320, 8, 20)])
def test_the_edges(game, paddle, ball, x, y, degrees):
    send(ball, x, y, degrees)
    game.move_ball(paddle)
    game.move_ball(paddle)
    assert ball.radius - 6 <= ball.x <= 640 - ball.radius + 6 and ball.y >= ball.radius - 6
    assert (x == 8 and ball.dx > 0) or (x == 632 and ball.dx < 0) or (x == 320 and ball.dy > 0)


# ---- THE PADDLE

@pytest.mark.parametrize("place,degrees", [(-1, -60), (-0.5, -30), (0, 0), (0.5, 30), (1, 60)])
def test_where_the_ball_lands_decides_the_direction(paddle, ball, place, degrees):
    ball.x = paddle.x + place * (paddle.rect.width / 2 + ball.radius)
    ball.bounce_off_paddle(paddle)
    assert math.degrees(math.atan2(ball.dx, -ball.dy)) == pytest.approx(degrees)


def test_a_bored_ball_bounces_with_a_random_change(names, paddle, ball):
    ball.x = paddle.x
    angles = []
    for _ in range(names["BORED_RETURNS"] + 5):
        ball.bounce_off_paddle(paddle)
        angles.append(math.degrees(math.atan2(ball.dx, -ball.dy)))
    assert angles[:3] == pytest.approx([0, 0, 0])
    assert all(0 < abs(angle) <= 20 for angle in angles[3:])


def test_the_ball_never_jumps_through_the_paddle(names, game, paddle, ball):
    for i in range(300):
        send(ball, paddle.x + random.uniform(-45, 45), paddle.y - 40 - i / 50, 180 + random.uniform(-20, 20))
        events = []
        for _ in range(9):
            events += game.move_ball(paddle)
        assert events == ["return"]


def test_the_paddle_stays_in_the_screen(paddle):
    y = paddle.y
    for action, side in [(LEFT, "left"), (RIGHT, "right")]:
        for _ in range(200):
            paddle.play_step(action)
        assert abs(getattr(paddle.rect, side) - (0 if side == "left" else 640)) <= 1
    assert paddle.y == y


def test_losing_the_ball(names, game, paddle, ball):
    paddle.x = 60
    paddle.updateRect()
    send(ball, 500, 480, 180)
    events = game.move_ball(paddle) + game.move_ball(paddle)
    assert events[0] == "lost"
    assert paddle.feel(["lost"]) == (names["REWARD_LOST"], True, 0)


# ---- THE GAME

def test_the_state_has_the_size_the_brain_expects(names, game, paddle, ball):
    for _ in range(300):
        paddle.play_step(random.choice([LEFT, STAY, RIGHT]))
        if "lost" in game.move_ball(paddle):
            game.reset()
        state = paddle.get_state(ball)
        assert len(state) == names["WORLD_STATES"]
        assert all(-1.05 <= number <= 1.05 for number in state)


def test_a_paddle_that_follows_the_ball_can_win(names, game, paddle, ball):
    hits = 0
    for _ in range(60_000):
        paddle.play_step(follow(ball, paddle))
        events = game.move_ball(paddle)
        assert "lost" not in events
        hits += events.count("block")
        if game.hasWon():
            break
    assert game.hasWon()
    assert hits == sum(names["ROW_STRENGTHS"]) * names["COLUMNS"] == 100


def test_a_new_game_keeps_the_brain(names, game, paddle):
    brain = paddle.model
    for row in game.grid:
        for block in row:
            block.strength = 0
    game.finish_game()
    assert (game.n_games, game.n_wins, paddle.n_games) == (1, 1, 1)
    assert paddle.model is brain and paddle.score == 0
    assert len(names["standing_blocks"](game.grid)) == 40


def test_one_decision_lasts_four_frames(names, game, paddle):
    seen = []
    paddle.get_action = lambda state: seen.append(state) or RIGHT
    x = paddle.x
    for _ in range(8):
        game.update()
    assert len(seen) == paddle.n_moves == len(paddle.memory) == 2
    assert paddle.x == x + 8 * names["PADDLE_SPEED"]
    assert (paddle.memory[0][3] == paddle.memory[1][0]).all()  # one ends where the next begins


def test_the_reward_of_every_frame_of_a_decision_counts(names, game, paddle, ball):
    paddle.get_action = lambda state: STAY
    send(ball, paddle.x, paddle.y - 15, 180)  # it touches the paddle in the first frames of the decision
    for _ in range(4):
        game.update()
    assert paddle.memory[-1][2] == names["REWARD_RETURN"]
    assert paddle.memory[-1][4] is False


def test_playing_teaches_and_then_it_stops(names, game, paddle):
    for _ in range(400):
        game.update()
    assert paddle.trainer.n_steps > 0
    paddle.n_moves = names["LEARN_MOVES"]
    n = paddle.trainer.n_steps
    for _ in range(100):
        game.update()
    assert paddle.trainer.n_steps == n
