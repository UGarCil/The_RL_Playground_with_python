# Flappy Bird

A bird that learns to fly between pipes. It was drawn in the designer (the bird as an agent, and one pair of pipes as walls) and exported with **Export > As AI agents**. Everything else was added to `rl_output.py`.

```
python examples/flappy_bird/rl_output.py
```

The bird learns during its first 80 000 moves, about 3 minutes, and then it only plays. The title of the window shows the score and the record. Set `FPS = 60` to watch it at a normal speed, but it learns much more slowly then. Press **S** to save what it learned.

## The bird has no parts
Its `x` never changes. The only thing it controls is its vertical `velocity`: a flap sends it up at `MAX_VELOCITY`, and gravity pulls it down until it falls at `MAX_VELOCITY`. The `angle` is always calculated from the velocity, so they can't disagree.

Its `hitbox` doesn't rotate. The rect of a sprite grows when it turns, and the bird would crash into pipes that it isn't touching.

## The pipes are a compound: `PIPES`
`Pipes(top, bottom, x)` holds the two game objects from the drawing, and decides where they go:

1. Choose a random `gap`.
2. Place the top pipe at a random height.
3. Place the bottom pipe one gap below, at the same `x`.

The first pair begins at 2/3 of the screen, and the rest follow with a fixed spacing. A pair that leaves the screen goes back to the end of the line, with a new gap. The positions in the drawing are not used, and both pipes have the same scale, tall enough to always reach the edge of the screen.

## What the brain sees and does

| Input (4 numbers) | Output (one of 2) |
|---|---|
| its velocity | flap |
| distance to the next pipes | do nothing |
| distance to the end of the top pipe | |
| distance to the beginning of the bottom pipe | |

Passing a pair gives +1, and crashing gives -1.

## Results
Nine birds, each with its own brain, played 6 games after learning. A game was stopped at 200 pairs of pipes.

- 36 of the 54 games got to 200.
- 7 of the 9 birds are experts. The other two stayed weak (from 3 to 111 pairs). If yours is one of them, run it again.

## What it needed to learn

| Change | Why |
|---|---|
| Random moves flap 1 in 30 times | With 1 in 2, the bird lives against the ceiling and never sees a gap |
| The trainer of [the third Snake](../snake_full_board/README.md) | With the exported one, the bird passed almost no pipes in the same number of moves |
| Rewards of 1 instead of 10, and a learning rate that fades | Without them, the bird learned and then **forgot**: from 20 to 96 pairs per game at its best, down to 2 to 53 |
