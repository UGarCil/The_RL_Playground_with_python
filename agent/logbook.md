# Logbook

## 2026-12-23 · Restructure to src/ and first spec drafts

**Decisions (human)**
- Restructure before adding features. Existing scripts are replaced only after asking, with no backup.
- Exports stay in a single file. Senses such as antennae are written by the student, not included in the template.
- Snake will be rebuilt from chapters 5 and 6 of the book.

**Findings**
- PyQt5 5.15.12 crashes on Windows when a `QApplication` is created, because the only Qt build there is 5.15.2. 5.15.11 works, so the version is capped in `pyproject.toml`.
- `.venv` was running a regular installed copy of rlpp, not this folder. It is now an editable install.
- The state x event table exposed two bugs in the Stamp tool. A test confirmed that sprites with the same filename overwrite each other when saved.
- Chapters 7 and 8 have students call `update_position()` themselves, so the template must not call `update()` for every object.

**Checks**
- Exported scripts were byte-identical before and after the move.

**Approval (human)**
- Dossier, data definitions, module guide and backlog approved, with the three answers in dossier §10: relative sprite paths, declining writes nothing, and one question for both RL files.

## 2026-12-23 · Code split into modules (RLPP-02)

**What changed**
- `constants.py`, `mainUI.py` and the two processors became `config`, `object_types`, `canvas`, `sprites`, `project_store`, `exporter` and `designer`, each with its `.md`. `map_json` still works as the book teaches.
- `tests/test_architecture.py` is the dependency gate: it fails if a module uses another one, Qt or OpenCV against the module guide, or has no document.

**How it was checked**
- The same script of clicks, scrolls, menus and saves ran on the old and the new designer. 40 of 44 files (screenshots, projects, scripts) were byte-identical.
- The other 4 are screenshots of the Enemies tab. Its panel had a different layout from the other tabs, which cut off its "+" button. All tabs now share one class.

**Findings**
- Saving fails in a folder with accents, because OpenCV can't open those paths on Windows. Added to RLPP-03.
- PyQt6 6.12 and PySide6 6.12 both open a window on this machine. Both need Python 3.10 or newer.

## 2026-12-23 · Designer moved to PySide6 (RLPP-10)

**Decision (human):** PySide6 instead of PyQt6. It is available under the LGPL, while PyQt is GPL. Python 3.10 is now the minimum.

- Only `designer` and its tests changed. Saved projects, exported scripts and the drawing area were identical to the PyQt5 version.
- The Windows 11 style of Qt 6 hid the borders of the buttons and the names of the tabs. The designer now uses the Fusion style. This was only visible in a screenshot with the real Windows platform, not in the headless tests.

## 2026-12-23 · The Export menu creates the scripts (RLPP-05)

- Export saves the project and writes the script. If the script is already there it asks first, with "No" as the default. "No" writes nothing.
- Checked with a copy of the Snake drawing: `output.py` and `rl_output.py` ran without errors.

**Findings for the next tasks**
- "+" saves a resized copy next to the chosen image. Choosing one of the sprites of rlpp writes into the package itself (`res_32/agents/head_32.png`). Added to RLPP-03.
- In the Snake drawing, the head and the two body parts are all agents, so the export gives each one its own brain.
- The sprites are 24 px but were placed 25 px apart, because the canvas has no grid.

## 2026-12-23 · Sprites and paths fixed (RLPP-03)

- Different images with the same name get their own files. Folders with accents work. Adding a sprite no longer writes next to the original.
- Paths in projects are relative (`./images/<name>`), and exported scripts move to their own folder when they start. A test moves a game to another folder and runs it from outside.

**Experiment: how should the snake turn?** (20 x 15 grid, the template's network and training, 2 seeds each, about 250 games)

| Design | Inputs | Actions | Average food, games 50-100 | Games 150-200 |
|---|---|---|---|---|
| The book: left, ahead, right | 7 | 3 | 3.7 and 4.3 | 21.0 and 28.3 |
| Right, down, left, up. Reversing kills | 8 | 4 | 0.2 and 0.1 | 22.2 and 23.9 |
| Right, down, left, up. Reversing is ignored | 8 | 4 | 0.2 and 0.8 | 22.7 and 26.0 |

The 4 directions start more slowly and end at a similar level. Two seeds are too few to rank the small differences at the end.

## 2026-12-23 · Snake example (RLPP-06)

**Decisions (human):** three actions (left, straight, right), a grid, and the snake as a list of body parts inside the agent, with the head first.

- Three runs of the real script, 48 s each: about 20 pieces of food per game after 150 games, and records of 40, 44 and 44.
- `tests/test_example_snake.py` checks the rules: moving, growing, dying, hunger, senses and new food.

**Finding for the book, chapter 6**
- `get_food` returns the food as east, south, west, north, while the dangers are left, ahead, right. The snake doesn't know where it is facing, so it doesn't learn: 0.1 to 0.8 pieces of food per game, against 20 to 25 when the food is also relative to the snake. The example uses the relative version.
- The distance to the food uses `self.x + food.x`. It should be `self.x - food.x`.

## 2026-12-23 · Snake with free space (RLPP-07)

- `examples/snake_free_space` is the Snake example plus one sense: the share of the free cells that can be reached after each move (flood fill). Nothing else changed.
- Same 160 games, 3 runs each, real scripts. Food per game in games 130 to 160: 24.2, 23.2, 23.5 without the sense, and 54.0, 51.2, 49.5 with it.
- In a prototype, "is there enough room for my body?" worked about as well, and "which move leaves the most space?" a little worse. The share of free cells was chosen because it is the simplest to explain.
- Compare by number of games, not by time: better snakes play longer games, so a time limit stops them while they are still exploring.

## 2026-12-23 · Snake that fills the board (RLPP-11)

**Request (human):** apply the suggestions to finish the game, with notes from another assistant as input.

- `examples/snake_full_board`: a way out (can it reach its tail?), a safety rule, restlessness, school in 8 x 6, and Double DQN. Each idea was measured alone in a prototype before building it.
- Real script, 8 brains, 400 s each: 70 of 268 full boards (26%), and every brain won at least once. Typical game: 298 of 300 cells.
- **Control:** random safe moves win 73 to 76% of the 8 x 6 boards, so results there say little about the brain. In 20 x 15 they fill 18%, against 99% for the trained snake. Compare on the big board.
- From the notes: the target network was essential, and the safety mask too. The trap penalty (-5) gave 0% wins, and the step penalty no clear change. The full-grid network was worse in the same time.
- A wrong guess: that the rule blocked the last bite. Allowing it changed nothing. Failed games have 2 free cells and only one safe move at each step.

## 2026-12-23 · Flappy Bird (RLPP-12)

**Decisions (human):** the bird only changes its velocity, and its angle shows it. PIPES is a compound of two game objects, and the script places them: a random gap, the bottom pipe follows the top one, the first pair at 2/3 of the screen and a fixed spacing. The drawn positions are not used.

- Real script, 9 brains, 6 games each after learning, stopped at 200 pairs: 36 of 54 games got to 200. Two of the nine birds stayed weak.
- Random flaps: 1 in 30 learned best, and 1 in 2 almost nothing. The exported trainer passed almost no pipes in 60 000 moves (3 seeds).
- **Learning and forgetting:** with rewards of 10 and a fixed learning rate, birds got worse after about 60 000 moves. Rewards of 1 and a fading rate fixed it. A smaller fixed rate alone didn't.
- The drawn pipes were 225 and 240 px tall, too short for a gap near the edges. The script uses one scale for both (3.2).
- The Snake tests no longer depend on the cell where the snake starts.

## 2026-12-23 · Breakout (RLPP-13)

**Decisions (human):** the color of a block is its strength, the ball collides with its radius, and the blocks form a list (ROW, GRID) that decides the width of the screen.

- Real script, 9 paddles, 10 games each after learning: 90 of 90 won, in about 24 000 frames per game.
- **Control:** a rule written by hand that follows the ball also wins always, in about 17 000 frames. So the brain learned to return the ball, not to aim.
- One decision every 4 frames was the big change. A reward for each block made it worse, and so did seeing the blocks (4 seeds each; numbers in the README of the example).
- A broken block stays in the GRID with strength 0, so its place never changes.
- Brains saved with the S key are ignored by git (`examples/*/model/`).

## 2026-12-24 · Export for LM Studio, and a Snake that uses it (RLPP-09)

**Decisions (human):** a third export, "As LMStudio endpoint", with a brain file that asks LM Studio in the place of `Linear_QNet`. The model for the tests is `google/gemma-4-e4b`.

- `llm_output.py` and `Brain.py`. The game waits for each answer. No PyTorch and no new library.
- The classes that both agent scripts share moved to their own templates. The export for AI agents didn't change by a single byte.
- Limiting the answers to a list of actions gave no wrong answers, and stopped Gemma from thinking first: about 0.15 s per move, against up to 1.7 s. Turning reasoning off with `reasoning_effort` was slower, and it walked into danger in 1 of 4 questions, so it isn't used.
- **The words matter more than expected:** 7.8 to 29.1 pieces of food per game with the same model and the same senses. The table is in the README of the example.
- **Controls**, 150 games each: Gemma 26.1, a rule written by hand 23.7 (another order of the same rule got 31.5 in 60 games), random safe moves 1.1. It plays like a good rule.
- With these senses there are 64 states, so asking about each one once is enough to measure many games. 285 live moves gave the same answers as that table.
- The tests use a small fake server, so they need neither LM Studio nor a model.
