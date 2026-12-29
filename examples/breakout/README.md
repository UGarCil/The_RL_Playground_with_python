# Breakout

A paddle that learns to keep the ball in the game until every block is broken. It was drawn in the designer (the paddle as an agent, four blocks as walls and the ball as food) and exported with **Export > As AI agents**. Everything else was added to `rl_output.py`.

```
python examples/breakout/rl_output.py
```

The paddle learns during its first 60 000 decisions, about 3 minutes, and then it only plays. The title of the window shows the score, the record and the wins. Set `FPS = 60` to watch it at a normal speed, but it learns much more slowly then. Press **S** to save what it learned.

## The blocks: `BLOCK`, `ROW` and `GRID`
- A `BLOCK` has a `strength`, and its color is always calculated from it. Teal is 4, red 3, orange 2 and green 1. Each hit takes away 1.
- A `ROW` is a list of blocks, and the `GRID` is a list of rows.
- A block with strength 0 is broken. It stays in its place in the `GRID`, but it can't be seen or hit.

The blocks decide the width of the screen: `COLUMNS` times the width of the sprite. The positions in the drawing are not used. To change the level, change `COLUMNS` and `ROW_STRENGTHS`.

## The ball is a circle
To know if the ball touches a rect, find the point of the rect that is closest to the center of the ball. If it's closer than the `radius`, they touch. The same point tells which side was hit.

- The ball moves in small steps, so it can't jump through the paddle.
- It hits only one block in each step, the closest. With two, it would bounce twice and go through.

## The paddle can aim
The place where the ball lands decides where it goes: straight up from the center, and up to 60 degrees from the ends. After 3 returns without hitting a block, the bounce changes a little at random. Without that, the ball could repeat the same path forever.

## What the brain sees and does

| Input (5 numbers) | Output (one of 3) |
|---|---|
| where the paddle is | left |
| how far the ball is to its right or left | stay |
| how far down the ball is | right |
| the direction of the ball, in x and y | |

Returning the ball gives +1, and losing it gives -1.

## Results
Nine paddles, each with its own brain, played 10 games after learning. **They won all 90**, in about 24 000 frames per game.

It doesn't aim at the blocks. A rule written by hand, "go where the ball is", also wins every game, in about 17 000 frames. The brain discovered something similar by itself, and is a little slower.

## What it needed to learn
Games won after learning, with 4 paddles each:

| Version | Games won |
|---|---|
| One decision per frame, with a reward for each block (and 90 000 decisions) | 39 of 76 |
| One decision every 4 frames | 67 of 71 |
| The same, **without** a reward for blocks | **80 of 80** |

- **One decision every 4 frames:** one frame changes almost nothing, so it's hard to know which decision was good.
- **No reward for blocks:** it comes long after the decision that caused it, so it was mostly noise.
- **Seeing the blocks didn't help.** This was tested with the reward for blocks, so compare it with 67 of 71. With the strength of each column as 10 more inputs, it won 22 of 80. With the direction of one remaining block, 61 of 76.

Try to teach it to aim! It would need to win in fewer frames than the rule written by hand.
