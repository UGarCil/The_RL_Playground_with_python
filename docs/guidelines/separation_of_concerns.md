# Separation of concerns: ownership, writers and scenarios

Companion to `code_practices.md` (how to write a data definition and a template) and `modularity.md` (how to lay out folders and modules). Those two documents say *how* to build. This one says *where things go* and *how to find what you haven't thought of yet*.

Read it before writing `docs/spec/data_definitions.md` and `docs/design/module_guide.md` for a new project. Read it again whenever you are unsure which module a value, method or calculation belongs in.

---

## 1. The principle

> A clear separation of concerns gives every piece of information a **single owner**: the module whose data definition it belongs to. Behaviour lives with the information it reads and protects. Other modules **ask the owner** instead of recomputing the information or keeping copies of it.
>
> In a GUI over a simulation, a button may lay itself out, track its hover state and animate, because that information is *about the button*. It must not compute a metric, store a result or decide an outcome, because that information belongs to the *domain*.
>
> The test of a boundary: **if this rule of the domain changed, how many modules would I have to edit?** The answer should be one.

The aim is not "behaviour here, data there". A well-built module usually holds both: a `Histogram` keeps the tally *and* the `add()` that protects it. The aim is that every piece of information has exactly one home, and that its rules are enforced in that home.

---

## 2. Vocabulary

| Term | Meaning |
|---|---|
| **Information** | A fact in the problem world (the number of dice, the snake's position). Several *names* in the code can refer to one piece of information. |
| **Owner** | The module whose data definition contains a piece of information. It is responsible for that information's invariants. |
| **Writer** | Any code allowed to *change* a value. |
| **Single-writer principle** | Each piece of mutable state has exactly one writer. Everyone else reads it or asks the writer to change it. |
| **Invariant** | A rule that must always hold (e.g. "the counts add up to k"). An invariant can only be guaranteed if one writer controls every value it involves. |
| **Projection** | A value computed from the owner's state when needed: a label, a bar height, a pixel position. It cannot go stale. |
| **Command** | A request sent to the owner ("change n", "turn left"). The owner decides whether and how to carry it out. |
| **Copy** | Independent storage of the same information that must be kept in sync by hand. **This is the hazard.** |
| **Transitional information** | Information that exists only *between* two events: a roll decided but not yet recorded, a key pressed but not yet applied. It is easy to forget and needs an owner like any other information. |

### A value in two domains

A button labelled "n = 2" seems to live in two domains: the screen and the statistics. It doesn't hold two pieces of information. It holds:

- its own information: its rectangle, hover state, label format and enabled flag (owned by the button);
- a **projection** of `n`, built from the owner each frame;
- a **command** (`cycle_n`), which asks the owner to change `n`.

So the button touches both domains without owning both. **Encapsulation does not mean every name stays inside one module. It means every piece of state has one place that protects it.** You do not need a `ButtonMetrics` class, because the button contains no metrics.

What breaks this is a **copy**. If the button kept its own `self.n` and the keyboard shortcut changed `experiment.n`, the two would disagree. Whenever you find two variables that must "stay in sync", you have a copy. Replace one of them with a projection or a command.

---

## 3. Deciding what enters a module

Ask these questions for every piece of information:

1. **Who writes it?** It belongs with its writer. Two writers means a design problem to resolve before writing code.
2. **Which invariant is it part of?** Values bound by one rule live together, behind one writer.
3. **Can it be derived?** If so, don't store it. Compute it from the owner, or cache it with an explicit rule for when the cache becomes invalid.
4. **What would make it change?** Values that change for different reasons (a domain rule vs. a screen size) belong in different modules.
5. **How long does it live?** Information that only exists for one frame, one animation or one request usually belongs to the layer that controls that lifetime.

A calculation goes **wherever its inputs are owned**. The mean of a tally belongs with the tally. An eased axis maximum that depends on frame time belongs to the view. "No calculations in the UI" is too blunt a rule. "No *domain* calculations in the UI" is the right one.

### This extends your HtDP chain

> information domain → data definitions → templates → code → modules

The step from data definitions to modules is where ownership decides the layout:

> **A module is a cluster of data definitions that share an invariant or a single writer.**

Clustering definitions early ("what travels together?") is good practice. The writer and invariant questions make that clustering concrete instead of intuitive.

---

## 4. When keeping things together is right

Merging is not always wrong. Keep information and behaviour in one object when:

- **They share an invariant.** The tally, `k` and `add()` must change together. Splitting them would let the invariant break.
- **The information is presentation-only.** A slider's value, drag state and drawing are all about the slider. Splitting a widget into a model and a view just adds ceremony.
- **The boundary would force many arguments across it.** A function that needs nine loose parameters is a sign the boundary is in the wrong place. Bundle the parameters into one object, or move the boundary.
- **It's a performance hot path.** A batch operation (`do_rolls(m)`) can avoid per-call overhead across layers. Document the reason.
- **It's a throwaway prototype**, where discovering the domain matters more than structure. Separate the concerns before the prototype becomes the product.

Separate them when **any** of these is true:

- you want to test the rules without the screen (or the database, the network, the GPU…);
- changing a presentation constant should leave the rules alone;
- the rules might run without a display: headless, in batch, many times quickly, or driven by an agent.

---

## 5. The three information domains of an interactive program

A dossier naturally describes the **problem domain** (the statistics, the biology, the chemistry). An interactive program has at least two more, and in practice most bugs live in them:

| Domain | Contains | Examples |
|---|---|---|
| **Problem** | the facts and rules the program exists to model | outcomes, tallies, theoretical distributions; snake cells and collision rules |
| **Time** | phases, transitional and pending information, what happens *between* events | animation phase, a decided-but-not-recorded roll, a buffered key press, a run in progress |
| **Interaction and presentation** | layout, scales, input, what the user sees and can do | y-axis range, control positions, minimum window size, colours derived from state |

**Each domain gets data definitions with interpretations, invariants and examples**, just like the problem domain. Presentation invariants are as testable as statistical ones, e.g. "bars never exceed the plot area", "every control is visible at the minimum window size".

---

## 6. Finding the scenarios you haven't thought of

You can't list every scenario, but you can be systematic about where they hide. Work through these for every project:

### 6.1 Boundaries of every definition
For each data definition, write examples at: empty, one, the minimum, the maximum, the largest realistic value. HtDP already asks for examples. Apply this to *all three domains*, not just the problem domain.

### 6.2 The state × event table
Write every state machine as a table: every state × every event → next state (or "ignored"). **Every cell must be filled in.** Prose descriptions of state machines hide gaps. A table makes an empty cell visible.

### 6.3 Interleavings: "what if this event arrives *during* that phase?"
For every phase that lasts longer than an instant, ask what each event does in the middle of it. This is how transitional information is found, and it needs an owner (§2).

### 6.4 The writer audit
List every mutable value and every piece of code that changes it. More than one writer, or a presentation module writing problem-domain data, is a warning sign that needs fixing before more code builds on it.

### 6.5 Look at it
For anything visual, render it (headless rendering is fine) at the minimum supported size and the extreme examples from §6.1, and compare it with the layout specification. A screenshot is a test of the presentation definitions.

### 6.6 A fresh review
At the end of a milestone, have someone who didn't write the code (a person or a separate agent) review it against the dossier and the data definitions. The author's blind spots are, by definition, invisible to the author.

You will still miss things. That is the feedback loop described in `modularity.md`. The goal of ownership is that **a missed scenario is cheap to fix**: one owner means one module to edit and one test to add.

---

## 7. Worked example A: Snake

A naive design merges everything into the body part:

```
BODY_PART = pygame.Rect with a sprite and an (x, y) pixel position.
            Its colour is lerped from its position on the grid.
SNAKE     = list of BODY_PART
RES = 32; GRID = [n, m]; SCREEN = [n*RES, m*RES]
```

Sort what `BODY_PART` contains by kind:

| Information | Domain | Kind |
|---|---|---|
| grid cell (col, row) | problem | **state**: written by the move step |
| pixel rect = cell × RES | presentation | **derived** from the cell and RES |
| colour = lerp(cell, GRID) | presentation | **derived** from the cell and GRID |
| sprite | presentation | asset |

Only the cell is real state. The rest are projections. Storing the truth in a `pygame.Rect` puts the game's rules in *pixels*: collisions use `colliderect`, movement means "add RES", changing RES changes the logic, and the rules can't be tested without pygame.

### Separated design

```
# Problem domain (pure; no pygame)
CELL      = (col, row)            0 <= col < n, 0 <= row < m
SNAKE     = sequence of CELL, head first
            invariants: consecutive cells are adjacent;
                        no cell repeats while alive
DIRECTION = UP | DOWN | LEFT | RIGHT
GAME      = (snake, direction, food: CELL, alive: bool, score: int)
            single writer: step(GAME, DIRECTION | None) -> GAME

# Time domain
PENDING_DIRECTION = DIRECTION | None
            at most one per tick; never the reverse of the current direction
            owner: the game (it is a rule of the game, not of the keyboard)

# Presentation domain (reads only)
cell_to_rect(CELL, RES)  -> Rect
cell_colour(CELL, GRID)  -> RGB
    r = round(255 * col / (n - 1)),  g = round(255 * row / (m - 1))
    boundary: n == 1 or m == 1 -> divide by zero; define the colour for it
draw_snake(surface, SNAKE, RES, GRID, sprite) -> None
```

Two things came out of writing these definitions down:

- **Defining `cell_colour` on its own exposed a boundary bug** (a grid one cell wide). It would have stayed hidden inside a sprite class.
- **The pending direction is transitional information** (§2), found by asking the interleaving question (§6.3): "what if two keys arrive within one tick?" Without a definition, the classic bug appears. Moving right, the player presses UP then LEFT within one tick, the snake reverses into itself and dies.

### State × event table (excerpt)

| State \ Event | arrow key | tick | collision | pause | restart |
|---|---|---|---|---|---|
| PLAYING | set pending (if not a reverse) | apply pending, move, check food/collision | → DEAD | → PAUSED | ignored |
| PAUSED | ignored | ignored | — | → PLAYING | ignored |
| DEAD | ignored | ignored | — | ignored | → PLAYING (new GAME) |

### Is merging ever fine here?
Yes, if the game is tiny, is always drawn, and will never be simulated without a screen. Ask the questions in §4: do you want to test the rules without pygame, change RES freely, or let an AI play 10,000 games? If any answer is yes, separate them.

---

## 8. Worked example B: Dice Pair (case study)

Dice Pair is a pygame tool that rolls `n` dice and builds a histogram of the sums. Its v1 had a clean problem-domain core and well-tested statistics. Every bug found in review sat in a domain the documents had left unspecified:

| Bug | Domain | Root cause | The practice that prevents it |
|---|---|---|---|
| Bars drew far above the plot in Relative frequency mode with few rolls | presentation | No invariant for the axis. With k = 1, one bar is at 1.0, but the axis was fixed at 1.25 × the largest probability (≈ 0.21). | §5 presentation definitions; §6.1 boundary k = 1 |
| A control was drawn off-screen | presentation | No rule "every control is visible at the minimum window size", and nobody looked | §5; §6.5 |
| The readout printed a literal "N" | presentation | The view never received the target; nobody looked | §6.5 |
| A roll could be recorded after the run ended, or twice | time | The decided-but-not-recorded roll had no definition and no owner, so it ended up in the UI with no guard | §2 transitional information; §6.3 |
| Raising the target after the run ended left it stuck in COMPLETE | time | Two documents contradicted each other, and the state machine was prose, not a table | §6.2 |
| The UI computed the mean and the expected value | ownership | These quantities were specified under "layout → readouts", so they were built where they were specified | §3: a calculation goes where its inputs are owned; specify derived quantities in the domain document, layout only says *where they appear* |
| The speed slider and the app each stored the speed | ownership | A copy kept in sync by hand | §2: replace copies with projections or commands |
| Module docs contradicted the code | documentation | The same facts were described in five places with no source of truth | §9 |

The lesson: **the documents were precise about the problem and loose about everything else.** Precision has to cover all three domains and the process of checking the work.

---

## 9. Documentation rules that support ownership

- **Each fact lives in one place; everything else links to it.** Data definitions live in `docs/spec/data_definitions.md`. A module's `.md` explains *why* the module is shaped the way it is. It does not restate signatures. Type hints carry the signatures. Use domain type aliases (`NDice = int`, `Outcome = tuple[Face, ...]`) so the hints themselves read as data-definition names.
- **Derived quantities are defined in the domain document with their owner.** Layout sections only say where things appear.
- **State machines are written as full state × event tables.**
- **Presentation and time get their own sections in `data_definitions.md`**, with invariants and examples.

---

## 10. Checklists

### Project start
- [ ] `agent/` contains only this project's logbook (clear anything left from a previous project).
- [ ] `.gitignore` has no patterns from a previous project and does **not** exclude the contract files (`AGENTS.md`, `dossier.md`, `docs/spec/`) unless that's deliberate.
- [ ] The dossier covers the three domains of §5, or explicitly says a domain doesn't apply.

### Before writing `data_definitions.md`
- [ ] Every piece of information has an owner and a single writer (§3).
- [ ] Derived information is marked as derived, with its inputs (§3).
- [ ] Transitional information found through the interleaving question has a definition (§6.3).
- [ ] Every definition has boundary examples (§6.1).
- [ ] Every state machine is a complete table (§6.2).
- [ ] Every literal that appears in two modules, or that a user might want to change, goes in the config object.

### Definition of done for a milestone
- [ ] Tests exist for each invariant, including presentation invariants.
- [ ] The writer audit finds one writer per value (§6.4).
- [ ] For UI work: a rendered screenshot at the minimum size and the extreme cases has been checked against the layout specification (§6.5).
- [ ] The docs have been compared against the code. Anything that drifted has been fixed at its single source (§9).
- [ ] A fresh reviewer has read the code against the dossier (§6.6).
- [ ] The logbook records the decisions made and the scenarios found late. Each one is a candidate addition to these guidelines.