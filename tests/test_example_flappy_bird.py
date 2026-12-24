"""The rules of examples/flappy_bird, played without waiting for the brain to learn them."""
import random
import sys
from pathlib import Path

import pytest

FLAPPY = Path(__file__).parent.parent / "examples" / "flappy_bird"
FLAP, NOTHING = [1, 0], [0, 1]
pytestmark = pytest.mark.req("G-03")


@pytest.fixture
def names(monkeypatch):
    """The names defined by the script, before its endless loop."""
    pytest.importorskip("torch")
    monkeypatch.syspath_prepend(str(FLAPPY))
    monkeypatch.chdir(FLAPPY)
    sys.modules.pop("Model", None)
    random.seed(0)
    script = FLAPPY / "rl_output.py"
    names = {"__name__": "flappy", "__file__": str(script)}
    exec(compile(script.read_text(encoding="utf-8").partition("while True:")[0], str(script), "exec"), names)
    yield names
    sys.modules.pop("Model", None)


@pytest.fixture
def game(names):
    return names["gameManager"]


@pytest.fixture
def bird(game):
    return game.agents[0]


# ---- PIPES

def test_the_line_of_pipes_starts_at_two_thirds_with_a_fixed_spacing(names, game):
    assert [pipes.x for pipes in game.pipes] == [426, 426 + 320, 426 + 640]


def test_every_pair_keeps_its_invariants(names, game):
    pipes = game.pipes[0]
    gaps, heights = set(), set()
    for _ in range(500):
        pipes.place(300)
        assert pipes.top.x == pipes.bottom.x == pipes.x == 300
        assert pipes.bottom_start() - pipes.top_end() == pipes.gap
        assert 140 <= pipes.gap <= 180
        assert pipes.top_end() >= 70 and 480 - pipes.bottom_start() >= 70  # both can be seen
        assert pipes.top.rect.top <= 0 and pipes.bottom.rect.bottom >= 480  # and none floats in the air
        gaps.add(pipes.gap)
        heights.add(pipes.top_end())
    assert len(gaps) > 30 and len(heights) > 100


def test_what_is_drawn_is_what_crashes(game):
    pipes = game.pipes[0]
    assert abs(pipes.top.rect.bottom - pipes.top_end()) <= 1
    assert abs(pipes.bottom.rect.top - pipes.bottom_start()) <= 1
    assert pipes.top.rect.width == pipes.bottom.rect.width


def test_moving_keeps_the_gap(game):
    pipes = game.pipes[0]
    before = (pipes.top_end(), pipes.bottom_start())
    pipes.move_to(100)
    assert (pipes.top_end(), pipes.bottom_start()) == before
    assert pipes.top.rect.centerx == pipes.bottom.rect.centerx == 100


def test_pipes_that_leave_go_to_the_end_of_the_line(names, game):
    for _ in range(2000):
        game.move_pipes()
        line = sorted(pipes.x for pipes in game.pipes)
        assert [b - a for a, b in zip(line, line[1:])] == [320, 320]
        assert line[-1] + 320 > names["SCREEN"][0]  # new pipes always appear outside of the screen


# ---- THE BIRD

def test_only_y_changes(bird, game):
    x = bird.x
    for action in [FLAP, NOTHING, NOTHING, FLAP]:
        bird.play_step(action, game.pipes[0])
        assert bird.x == bird.hitbox.centerx == x


def test_a_flap_goes_up_and_gravity_pulls_down(bird, game):
    y = bird.y
    bird.play_step(FLAP, game.pipes[0])
    assert bird.y == y - 8
    assert bird.velocity == -7.5
    for _ in range(100):
        bird.update_velocity()
    assert bird.velocity == 8


@pytest.mark.parametrize("velocity,angle", [(-8, -45), (-4, -22.5), (0, 0), (8, 45)])
def test_the_angle_comes_from_the_velocity(bird, velocity, angle):
    bird.velocity = velocity
    bird.update_angle()
    assert bird.angle == angle % 360


def test_the_hitbox_does_not_grow_when_it_turns(bird):
    size = bird.hitbox.size
    bird.velocity = 8
    bird.update_angle()
    bird.update_position()
    assert bird.hitbox.size == size
    assert bird.rect.height > size[1]


# ---- CRASHES, POINTS AND SENSES

def put(pipes, x, top_end, gap):
    pipes.gap = gap
    pipes.top.y = top_end - pipes.top.rect.height / 2
    pipes.bottom.y = top_end + gap + pipes.bottom.rect.height / 2
    pipes.move_to(x)


@pytest.mark.parametrize("y,crashes", [(240, False), (180, True), (300, True)])
def test_the_gap_is_safe_and_the_pipes_are_not(bird, game, y, crashes):
    put(game.pipes[0], bird.x, 170, 140)
    bird.y = bird.hitbox.centery = y
    assert bool(bird.has_crashed(game.pipes[0])) == crashes


@pytest.mark.parametrize("y", [5, 475])
def test_the_ceiling_and_the_ground_kill(bird, game, y):
    bird.y = y
    assert bird.play_step(NOTHING, game.pipes[0]) == (-1, True, 0)


def test_one_point_for_each_pair(bird, game):
    bird.get_action = lambda state: FLAP if bird.y > game.next_pipes(bird).bottom_start() - 50 else NOTHING
    scores = []
    for _ in range(1000):
        game.update()
        scores.append(bird.score)
    assert game.n_games == 0
    # the first pair is 287 pixels away from the bird. After it, there is one every 320, at 4 pixels per frame
    assert scores[-1] == (4000 - scores.index(1) * 4) // 320 + 1
    assert all(b - a in (0, 1) for a, b in zip(scores, scores[1:]))
    assert game.record == scores[-1]
    assert [m[2] for m in bird.memory].count(1) == scores[-1]


def test_the_senses(names, bird, game):
    pipes = game.pipes[0]
    put(pipes, bird.x + 160, bird.y - 96, 144)
    bird.velocity = -4
    state = list(bird.get_state(pipes))
    assert state == [-0.5, 0.5, -0.2, 0.1]
    assert len(state) == names["WORLD_STATES"]


def test_the_next_pipes_are_the_closest_not_left_behind(bird, game):
    first, second, _ = game.pipes
    first.move_to(bird.x)
    assert game.next_pipes(bird) is first
    first.move_to(-20)
    assert game.next_pipes(bird) is second


def test_random_moves_rarely_flap(names, bird):
    bird.n_moves = 0
    flaps = [bird.get_action([0, 0, 0, 0]) for _ in range(3000)].count(FLAP)
    assert 50 < flaps < 170  # 1 in 30


def test_it_learns_less_and_less_until_it_stops(names, bird, game):
    step = [0, 0, 0, 0], NOTHING, 0, [0, 0, 0, 0], False
    for _ in range(100):
        bird.remember(*step)
    rates = []
    for n_moves in (0, names["LEARN_MOVES"] // 2, names["LEARN_MOVES"]):
        bird.n_moves = n_moves
        bird.train_from_memory()
        rates.append((bird.trainer.n_steps, bird.trainer.optimizer.param_groups[0]["lr"]))
    assert rates == [(1, 0.0005), (2, 0.00025), (2, 0.00025)]  # nothing new in the last one


def test_a_new_game_keeps_the_brain(bird, game):
    brain = bird.model
    bird.y = 5
    bird.velocity = -8
    game.update()
    assert game.n_games == bird.n_games == 1
    assert bird.model is brain
    assert (bird.y, bird.velocity, bird.score, bird.isDead) == (229, 0, 0, False)
    assert game.pipes[0].x == 426
