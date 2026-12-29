"""The exported scripts: they must reproduce the canvas and run."""
import pygame
import pytest

KINDS = ["regular", "rl", "llm"]


@pytest.mark.req("R-05")
@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("scrolls,turns", [(0, 0), (0, 1), (5, 1), (-5, 3), (60, 2)])
def test_exported_sprite_matches_the_canvas(place, run_export, kind, scrolls, turns):
    drawn = place("agent", "agents/car_1.png", pos=(320, 240), scrolls=scrolls, turns=turns)
    [agent] = run_export(kind)["gameManager"].agents
    # the scale is saved with 4 decimals, so large sprites may differ by one pixel
    assert agent.image.get_size() == pytest.approx(drawn.image.get_size(), abs=1)
    assert (agent.x, agent.y) == (320, 240)
    assert agent.angle == drawn.angle


@pytest.mark.req("R-05")
@pytest.mark.parametrize("kind", KINDS)
def test_rotation_reaches_the_pixels(place, run_export, kind):
    drawn = place("agent", "agents/car_1.png", turns=1)
    [agent] = run_export(kind)["gameManager"].agents
    assert pygame.image.tobytes(agent.image, "RGBA") == pygame.image.tobytes(drawn.image, "RGBA")


@pytest.mark.req("R-05")
@pytest.mark.parametrize("kind", KINDS)
def test_every_object_is_exported_once(place, run_export, kind):
    for _ in range(3):
        place("wall", "walls/wall_0.png")
    place("agent", "agents/agent_0.png")
    game = run_export(kind)["gameManager"]
    assert [len(objs) for objs in (game.agents, game.walls, game.enemies, game.foods)] == [1, 3, 0, 0]
    assert sum(len(objs) for objs in game.all_game_objects) == 4


@pytest.mark.req("R-05")
@pytest.mark.parametrize("kind", KINDS)
def test_closing_the_window_ends_the_program(place, run_export, kind):
    place("agent", "agents/agent_0.png")
    names = run_export(kind)
    pygame.event.post(pygame.event.Event(pygame.QUIT))
    update = names["update"] if kind == "regular" else names["gameManager"].update
    with pytest.raises(SystemExit):
        update()
    pygame.display.init()


@pytest.mark.req("R-06")
def test_turning_changes_angle_without_wearing_out_the_sprite(place, run_export):
    place("agent", "agents/car_1.png")
    [agent] = run_export("rl")["gameManager"].agents
    before = pygame.image.tobytes(agent.image, "RGBA")
    agent.turn(90)
    assert agent.angle == 90
    for _ in range(27):
        agent.turn(10)
    assert agent.angle == 0
    assert pygame.image.tobytes(agent.image, "RGBA") == before


@pytest.mark.req("R-06")
def test_reset_keeps_the_brain_and_restores_the_body(place, run_export):
    place("agent", "agents/car_1.png", pos=(320, 240), scrolls=3)
    place("food", "food/food_1.png")
    game = run_export("rl")["gameManager"]
    [agent] = game.agents
    size, brain, food = agent.image.get_size(), agent.model, game.foods[0]
    agent.x, agent.isDead = 10, True
    agent.turn(30)
    game.reset()
    assert game.agents == [agent] and agent.model is brain
    assert (agent.x, agent.angle, agent.isDead, agent.image.get_size()) == (320, 0, False, size)
    assert game.foods[0] is not food


@pytest.mark.req("R-07")
def test_agent_learns_and_its_model_can_be_saved_and_loaded(place, run_export, tmp_path):
    place("agent", "agents/agent_0.png")
    game = run_export("rl")["gameManager"]
    [agent] = game.agents
    before = [p.detach().clone() for p in agent.model.parameters()]
    agent.play_step = lambda action: (1, agent.isDead, 0)
    for _ in range(5):
        game.draw()
        game.update()
    assert len(agent.memory) == 5
    learned = list(agent.model.parameters())
    assert any((a != b).any() for a, b in zip(before, learned))

    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_s))
    game.update()
    assert (tmp_path / "model" / "agent_0.pth").exists()
    agent.model.load("agent_0.pth")


@pytest.mark.req("R-10")
def test_map_json_writes_the_files_named_in_the_book(place, config_file, tmp_path):
    from rlpp import processor, rl_processor
    place("agent", "agents/agent_0.png")
    path = str(config_file())
    processor.map_json(path)
    rl_processor.map_json(path)
    assert {f.name for f in tmp_path.iterdir()} == {"config.json", "output.py", "rl_output.py", "Model.py"}
