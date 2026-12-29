# Snake with a language model

The same [Snake](../snake/README.md), with another brain: a language model that runs on your computer, in [LM Studio](https://lmstudio.ai). It was exported with **Export > As LMStudio endpoint**. It doesn't train, and it doesn't need PyTorch.

1. Open LM Studio and load a chat model. This example was made with `google/gemma-4-e4b`.
2. Start its server, at `http://127.0.0.1:1234`.
3. Run the game:

```
python examples/snake_llm/llm_output.py
```

The snake moves about 6 times per second, because the game waits for every answer. The title of the window shows the score, and how many answers were not an action.

## What changes when the brain is a language model

| | Snake that learns | This Snake |
|---|---|---|
| The brain | `Linear_QNet`, in `Model.py` | `LLMBrain`, in `Brain.py` |
| It reads | 7 numbers | words |
| It gives | `[0,1,0]` | `[0,1,0]` |
| To make it better | train it, or give it better senses | explain the game better, or give it better senses |

The body, the grid and the senses (`get_dangers`, `get_food`) are the same. `get_state` turns what they feel into words:

```
danger: LEFT
safe moves: STRAIGHT, RIGHT
the food is: ahead and to the right
```

`RULES` explains the game. LM Studio only lets the model answer with one of the `ACTIONS`. If an answer is still wrong, the snake moves at random and the mistake is counted.

## The words matter
The same model, with the same information, written in different ways. Average food in 60 games:

| `get_state` says… | `RULES` say only the goal | `RULES` also give advice |
|---|---|---|
| each fact alone (`danger ahead: yes`) | 7.8 | 10.3 |
| **lists of moves (`safe moves: LEFT, RIGHT`)** | 20.9 | **24.9** |
| what each move does (`LEFT: safe, towards the food`) | 19.6 | 29.1 |

The last one is the best, but there the script has done most of the thinking. This example uses the one in bold.

## Is it any good?
Average food in 150 games, with the same senses:

| Player | Average | Best |
|---|---|---|
| Random safe moves | 1.1 | 7 |
| A rule written by hand: a safe move towards the food | 23.7 | 51 |
| **Gemma** | **26.1** | 47 |

The [Snake that learns](../snake/README.md) gets 20 to 25 after 150 games of training. So the language model plays at about the same level from its first game, but much more slowly, and it follows our advice instead of discovering it.

With these senses there are only 64 different states, and with `TEMPERATURE = 0` the model gives the same answer to the same state. We asked it about the 64 once, checked that 285 moves of a real game gave the same answers, and played the 150 games with them.

## What it can't do
- **Learn.** It doesn't remember its games, or even its last move.
- **See the future.** Like the first Snake, it feels only the cells around its head, so it ends up trapped by its own body.
- **Play fast games.** The game waits for each answer, so games that need many decisions per second run in slow motion.
