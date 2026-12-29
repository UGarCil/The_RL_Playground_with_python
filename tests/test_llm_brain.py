"""The brain that asks LM Studio: what it asks, how it reads the answer, and what it says when something is wrong."""
import pygame
import pytest

pytestmark = pytest.mark.req("G-05")
STATE = {"danger ahead": True, "food": "to the left", "distance": 3}


@pytest.fixture
def game(place, run_export, lm_studio):
    """An exported game whose brain talks to the fake LM Studio."""
    place("agent", "agents/agent_0.png")
    names = run_export("llm")
    lm_studio.connect()
    return names["gameManager"]


@pytest.fixture
def brain(game):
    return game.agents[0].brain


def test_the_question_has_the_rules_the_state_in_words_and_the_only_valid_answers(brain, lm_studio):
    brain.choose(STATE)
    [question] = lm_studio.questions
    assert [m["content"] for m in question["messages"]] == [
        brain.rules, "danger ahead: yes\nfood: to the left\ndistance: 3"]
    schema = question["response_format"]["json_schema"]["schema"]
    assert schema["properties"]["action"]["enum"] == ["LEFT", "STRAIGHT", "RIGHT"]


@pytest.mark.parametrize("name,action", [("LEFT", [1, 0, 0]), ("STRAIGHT", [0, 1, 0]), ("RIGHT", [0, 0, 1])])
def test_the_answer_becomes_an_action_array(brain, lm_studio, name, action):
    lm_studio.content = f'{{"action": "{name}"}}'
    assert brain.choose(STATE) == action
    assert (brain.answers, brain.mistakes) == (1, 0)


@pytest.mark.parametrize("content", ["", None, "LEFT", "[]", "{}", '{"action": "JUMP"}', '{"action": ["LEFT"]}'])
def test_a_wrong_answer_is_a_random_action_and_is_counted(brain, lm_studio, content):
    lm_studio.content = content
    assert sorted(brain.choose(STATE)) == [0, 0, 1]
    assert (brain.answers, brain.mistakes) == (1, 1)


def test_it_uses_the_loaded_model_that_can_chat(brain, lm_studio):
    brain.choose(STATE)
    assert lm_studio.questions[0]["model"] == "my-model"


def test_it_uses_the_model_named_in_the_script(brain, lm_studio):
    brain.model = "too-big"
    brain.choose(STATE)
    assert lm_studio.questions[0]["model"] == "too-big"


def test_it_says_that_no_model_is_loaded(brain, lm_studio):
    lm_studio.models = lm_studio.models[:2]
    with pytest.raises(SystemExit, match="no model loaded"):
        brain.choose(STATE)


def test_it_says_that_the_server_is_off(brain, lm_studio):
    lm_studio.close()
    with pytest.raises(SystemExit, match="doesn't answer"):
        brain.choose(STATE)


def test_it_says_why_a_request_is_refused(brain, lm_studio):
    brain.model, lm_studio.status = "my-model", 400
    with pytest.raises(SystemExit, match="refused"):
        brain.choose(STATE)


def test_the_game_gives_the_answer_to_the_agent_and_starts_again_when_it_dies(game, lm_studio):
    [agent] = game.agents
    actions = []

    def play_step(action):
        actions.append(action)
        agent.isDead = len(actions) == 2
        return 0, agent.isDead, 0

    agent.play_step = play_step
    pygame.event.clear()
    for _ in range(2):
        game.draw()
        game.update()
    assert actions == [[0, 0, 1], [0, 0, 1]]
    assert (agent.n_games, agent.isDead) == (1, False)


def test_the_export_does_not_need_pytorch(game, tmp_path):
    assert {f.name for f in tmp_path.glob("*.py")} == {"llm_output.py", "Brain.py"}
    assert "torch" not in (tmp_path / "llm_output.py").read_text() + (tmp_path / "Brain.py").read_text()
