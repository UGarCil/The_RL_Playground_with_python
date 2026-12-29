# Snake with free space

The same game as [Snake](../snake/README.md), with one more sense. The first Snake traps itself with its own body, because it sees only one cell around its head. This one also feels **how much free space each move leaves**.

```
python examples/snake_free_space/rl_output.py
```

## What changed
Only the senses. The rules, the rewards, the learning and the hidden layers of the network are the same.

| | Snake | Snake with free space |
|---|---|---|
| danger to the left, ahead, to the right | yes | yes |
| food ahead, to the right, behind, to the left | yes | yes |
| free space to the left, ahead, to the right | no | **yes** |
| `WORLD_STATES` | 7 | 10 |

`get_free_space` imagines each of the three moves, and counts the cells the snake could still reach from there (`count_reachable`). It works like water filling a room: begin in one cell, and spread to every neighbour that isn't blocked. The result goes from 0 (no way) to 1 (every free cell). A low number means that the move leads into a pocket.

## Does it help?
Average food per game, with the same 160 games for each, and three runs. The snakes stop making random moves after 120 games.

| Games | Snake | Snake with free space |
|---|---|---|
| 50 to 100 | 3.6, 4.3, 4.1 | 3.7, 3.4, 3.0 |
| 100 to 130 | 14.4, 16.8, 17.4 | 27.4, 31.1, 28.5 |
| 130 to 160 | 24.2, 23.2, 23.5 | **54.0, 51.2, 49.5** |
| Record | 47, 56, 41 | **97, 95, 76** |

While the moves are still random, the new sense makes no difference. Once the snake decides for itself, it eats more than twice as much.

The price is time: counting cells makes each move slower (about 480 moves per second instead of 830), and the games last longer.

## What it can't do yet
It still dies in the end, usually against its own body. The sense tells how big the space is now, not whether the snake can get out later, when its tail has moved. [Snake that fills the board](../snake_full_board/README.md) adds that.
