# Snake that fills the board

The third Snake. [The second one](../snake_free_space/README.md) dies when it traps itself. This one can finish the game: no free cells left.

```
python examples/snake_full_board/rl_output.py
```

The snake first learns in a small grid, in the corner of the screen, for about half a minute. Then it moves to the whole board and stops learning. A game there usually takes tens of thousands of moves. The title of the window shows how much of the board was filled, and the wins.

## Results
Eight snakes, each with its own brain, played 268 games on the full board (20 x 15 = 300 cells):

| | |
|---|---|
| Games that filled the whole board | 70 of 268 (26%), from 1 of 21 to 18 of 37 for each brain |
| Typical game | 298 of 300 cells |
| Games that ended early, under 15% | 6 of 268, starving while going in circles |

## What changed

| Change | Why |
|---|---|
| **A way out**: 3 new inputs. After each move, can the snake reach its own tail? | The tail always moves away, so a snake that can follow it isn't trapped |
| **A safety rule**: only moves that keep a way out are allowed | It removes the crashes. This is a rule written by us, **not something the snake learned** |
| **Restlessness**: more random moves after a long time without food | It breaks the circles |
| **School**: learn in 8 x 6, play in 20 x 15 | A snake gets long very soon in a small grid. The senses don't depend on the size, so the brain works in both |
| **A better trainer**: Double DQN with a target network, and small batches during the game (`Model.py`) | With the safety rule, the first trainer only learned to go in circles |
| `gamma` 0.99 instead of 0.96 | Consequences come later in long games. The evidence that it helps is weak |

## Who does the work, the rule or the brain?
Both. To find out, a snake with the same rule chose its safe moves **at random**, with no brain:

| Board | Random safe moves | Trained |
|---|---|---|
| 8 x 6 | wins 73 to 76% | wins 76 to 87% |
| 20 x 15 | fills 18% | fills 99% |

In a small board the rule is almost enough. In a big one, the brain is what finds the food in time. A trained snake without the rule won only 7 to 19% of the small boards.

## Ideas that didn't help
- **Punishing moves into small spaces** (-5): no wins at all. Late in the game every space is small, so the snake was punished for being long.
- **A small penalty for each move** (-0.01): no clear improvement.
- **Showing the whole board to a convolutional network**: worse in the same time. It is slower, and would need much more training.

## Why it doesn't always win
Most games that fail stop with 2 free cells. By then the snake has only one safe move each time, so it follows its tail in the same loop until it starves. The mistake happened long before, when it left two holes that it can't reach safely. Avoiding it needs a plan for the whole board.
