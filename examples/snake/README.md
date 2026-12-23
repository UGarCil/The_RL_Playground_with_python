# Snake

An agent that learns to play Snake. It was drawn in the designer (a head and one piece of food, each scrolled up 3 times to fill a cell) and exported with **Export > As AI agents**. Everything else was added to `rl_output.py`.

```
python examples/snake/rl_output.py
```

It needs PyTorch: `pip install -e ".[rl]"`. The title of the window shows the game, the last score and the record. The snake moves almost at random at first, and improves a lot after about 100 games, in less than a minute. Set `FPS = 15` to watch it calmly, and press **S** to save what it learned.

## The world is a grid
The screen has 20 x 15 cells of 32 pixels. The position of everything is a `CELL`, and pixels are only calculated to draw it. "Did I eat?" is simply `cell == food.cell`.

## The snake is a list of body parts
`Agent.body` is a list of `BodyPart`, with the head first. To move, each part takes the cell of the part ahead. To grow, a part is added to the tail. Only the agent has a brain. The parts give it sprites, and a sense of its own body.

## What the brain sees and does

| Input (7 numbers, 0 or 1) | Output (one of 3) |
|---|---|
| danger to the left, ahead, to the right | turn left, go straight, turn right |
| food ahead, to the right, behind, to the left | |

Eating gives +10, dying gives -10. A snake that takes too long to eat dies of hunger, so it can't go in circles forever.

**Danger and food are both seen from the point of view of the snake.** This matters more than the size of the network. If the food is given as east, south, west and north, the snake can't know which way to turn, because it doesn't know where it is facing. Average food per game, in games 150 to 200, with 3 runs of each:

| Food seen… | Run 1 | Run 2 | Run 3 |
|---|---|---|---|
| from the point of view of the snake | 20.3 | 21.0 | 24.9 |
| on the map | 0.1 | 0.1 | 0.8 |

## Where things live
- `BodyPart`, `Food`: where they are.
- `Agent`: its body, its senses (`get_dangers`, `get_food`) and its brain.
- `GameManager`: what involves more than one object, such as placing new food in a free cell.

## What it can't do yet
The snake sees only one cell around its head, so it doesn't know when it is trapping itself with its own body. A bigger network can't fix that, because the information isn't in the input. [Snake with free space](../snake_free_space/README.md) adds a new sense to solve it.
