# Project lifecycle: from idea to working software

Companion to:
- `code_practices.md`: how to write a data definition, a template and a function (HtDP).
- `modularity.md`: how to lay out folders, packages, module `.md` files and the logbook.
- `separation_of_concerns.md`: who owns each piece of information, and how to find missing scenarios.

This document says **in what order** to produce things, **which artifacts** to produce, **how they connect** (traceability), and **when a stage is finished**. It combines three sources:
- the document sequence used in scientific-computing software engineering (problem statement → SRS → VnV plan → module guide → module interfaces);
- Parnas's information hiding (each module hides one decision that is likely to change);
- an agent-driven delivery cycle (scenarios → task backlog → design and plan per task → automated gates → review → merge, with the harness improved from the mistakes it reveals).

**The human owns the decisions. Agents draft, investigate, implement and check.** Every stage ends with a human approving its artifacts. Changes to approved artifacts are explicit, reviewable commits, never silent edits.

Examples in this file come from the worked examples in `separation_of_concerns.md` (Snake, Dice Pair). They illustrate a practice; they are not requirements of any project.

---

## 1. The stages at a glance

```mermaid
flowchart LR
    B[0. Brief] --> S[1. Requirements<br/>dossier.md]
    S --> V[2. Verification plan<br/>vnv_plan.md]
    S --> MG[3. Module guide<br/>module_guide.md]
    MG --> MIS[4. Module interfaces<br/>module .md files]
    V --> BL
    MIS --> BL[5. Task backlog]
    BL --> T[6. Task cycle<br/>design → plan → code → gates → review]
    T -->|next task| BL
    T --> H[7. Harness and guideline improvement]
    H -.->|lessons| S
    H -.->|lessons| G[(docs/guidelines)]
```

| Stage | Question it answers | Artifact | Approved when |
|---|---|---|---|
| 0. Brief | What do we want, and why? | `docs/spec/problem_statement.md` | Goal, users and context are stated. Open questions are listed. |
| 1. Requirements | What must the system do, about what information? | `dossier.md` (project root) | §3 checklist passes |
| 2. Verification plan | How will we know each requirement is met? | `docs/spec/vnv_plan.md` | Every requirement has a verification method |
| 3. Module guide | Which modules exist, and what does each one hide? | `docs/design/module_guide.md` | Every anticipated change is hidden by exactly one module |
| 4. Module interfaces | What does each module offer, and what does it guarantee? | `<module>.md` next to each `.py` / `.ts` | Every access program has a signature, preconditions, effects and examples |
| 5. Backlog | In what order do we build it? | `docs/tasks/backlog.md` | Each task has an outcome, dependencies and linked requirements |
| 6. Task cycle | How do we build *this* piece? | `docs/tasks/<ID>/design.md`, `plan.md`, code, tests | Gates are green, review comments are resolved, the human understands the change |
| 7. Improvement | What did we learn? | `agent/logbook.md`, then guideline edits | Recurring mistakes have become a rule, a check or a test |

Stages 0–4 are **not** a waterfall to finish perfectly before coding. Make each one *good enough to start*, mark what is uncertain, and let tasks feed corrections back. The rule is that a correction is made *in the artifact* (with a commit), not only in the code.

---

## 2. Stage 0: brief / problem statement

Write it in plain language, one or two pages:

- **Problem**: what is hard or impossible today.
- **Goal**: what will be possible when this exists.
- **Users**: each kind of user and what they need from the system.
- **Context**: where it runs, what it touches (data sources, other systems, people).
- **First version**: what's in and what's explicitly out.
- **Open questions and assumptions**: listed, not hidden.

Refine the brief with an agent by asking it to find gaps, contradictions and existing solutions (analogous tools, domain standards). **Domain standards are often the most valuable thing found at this stage**, because they answer questions you didn't know you had.

---

## 3. Stage 1: requirements (`dossier.md`)

The requirements specification (SRS) **is** the dossier. It lives at the project root as `dossier.md`, so every agent sees it first. It grows through drafts during Stage 1. When it reaches convergence (the checklist below passes and the human approves it), it becomes a protected artifact (§14). Other documents link to its IDs and never restate them. Sections:

1. **Introduction and goals** (`G-xx`): from the brief.
2. **Scope and context**: a context diagram (§8) showing what's inside the system and what's outside it.
3. **Assumptions** (`A-xx`): what we take as true. Each one is a possible future requirement change.
4. **Information domain**: a short overview and the relationship diagram. The data definitions themselves (DD-xx) live in docs/spec/data_definitions.md, covering all three domains from separation_of_concerns.md §5 (problem, time, interaction and presentation), with interpretation, invariants, boundary examples and owner. The dossier refers to them by ID and never restates them.
5. **Functional requirements** (`R-xx`): *"The system shall …"*, each one testable and each linked to the goals and data definitions it serves.
6. **Non-functional requirements** (`NFR-xx`): scale, performance, usability, accessibility, portability, licensing, privacy. Each needs a measurable criterion ("fast-forward completes 10,000 rolls in under 1 s on a mid-range laptop", not "fast").
7. **Anticipated changes** (`AC-xx`): decisions likely to change (formats, vocabularies, storage technology, new metadata fields). **This list drives the module guide.**
8. **Unlikely changes** (`UC-xx`): things we deliberately treat as fixed. Writing them down makes the bet visible.
9. **Scenarios** (`SC-xx`): concrete walkthroughs of user goals as flowcharts (§8), including the failure paths.
10. **Glossary.**

### Checklist before approving the SRS
- [ ] Every requirement is testable, and none says *how* to build it.
- [ ] Every data definition has an owner, invariants and boundary examples.
- [ ] Derived information is marked as derived, with its inputs.
- [ ] Every state machine is a complete table (no empty cells).
- [ ] Transitional information found by the interleaving question has a definition.
- [ ] Every user type in the brief appears in at least one scenario.
- [ ] Every assumption either stays an assumption or has become a requirement or an anticipated change.
- [ ] Each fact appears in exactly one place. Other sections link to it.

---

## 4. Stage 2: verification plan (`vnv_plan.md`)

Write it **before** the design, so the design is shaped by what must be checked. For each requirement it says **how** it will be verified:

| Method | Good for | Example |
|---|---|---|
| Unit test from examples | data definitions, pure functions | the boundary examples in each `DD` become table-driven tests |
| Property-based test | invariants | "for any sequence of operations, the counts add up to k" (e.g. Hypothesis, fast-check) |
| Integration test | module boundaries | the experiment records a roll and the histogram view reads the updated tally |
| End-to-end / browser test | user scenarios | a scenario `SC-xx` executed in a real browser (e.g. Playwright) |
| Visual inspection (screenshot) | presentation invariants | rendered at the minimum size and with extreme data |
| Static check | structure and style | type checker, linter, dependency rules (§7) |
| Review | anything not automatable | a fresh reviewer (person or agent) against the SRS |
| Domain expert review | domain correctness | an expert in the problem domain checks a sample of outputs (a statistician checks the simulated distributions) |

### Traceability
Every test names the requirement it checks. In Python, use a marker:

```python
@pytest.mark.req("R-07")
def test_rejects_number_of_dice_outside_range(): ...
```

or in TypeScript, a tag in the test name: `test("[R-07] rejects a number of dice outside the range", …)`.

A small script reads the tags and builds the **traceability matrix** (requirement → modules → tests). It then fails the gate if any requirement has no test, or any test points to a requirement that doesn't exist. Keep the generated matrix in `docs/spec/traceability.md`. **Generated, never edited by hand.**

### Rules for tests (both agents and humans)
- Concise positive and negative cases. Only closely related edge cases.
- Examples from data definitions become tests directly (HtDP). If a data definition changes, its tests change in the same commit.
- Randomness and time are injected and fixed in tests (seeds, fake clocks).
- A failing gate is fixed, never weakened. Changing a gate is a separate, explicit, reviewable commit.

---

## 5. Stage 3: module guide (`module_guide.md`)

Decompose by **secrets**: each module hides one design decision that is likely to change (an `AC-xx` from the SRS). The module guide contains:

1. **Anticipated changes → modules table.** Every `AC` is hidden by exactly one module. An `AC` hidden by none, or by several, is a design defect.
2. **The module hierarchy**, grouped by kind of secret:
   - **Hardware / environment hiding**: file system, database engine, network, display, OS.
   - **Behaviour hiding**: the requirements themselves (input formats, rules, outputs). Changes when the SRS changes.
   - **Software decision**: data structures and algorithms chosen by the designers (not visible in the SRS).
3. **For each module**: its *secret*, its *service* (what it offers, in one or two sentences) and which requirements it implements.
4. **The uses diagram** (§8): which module calls which. **It must be acyclic.**
5. **Ownership**: the single writer of each piece of state (`separation_of_concerns.md` §6.4).

This is where `separation_of_concerns.md` becomes structure: *owner* = the module that hides the information, *single writer* = the only module whose access programs change it.

---

## 6. Stage 4: module interfaces

Each module's interface lives in the `.md` next to its source file (as `modularity.md` already requires). It is the contract that tests and other modules rely on:

- **Uses**: the modules this one depends on.
- **Exported types**: the data definitions this module owns.
- **State**: the hidden state variables, and their invariants.
- **Access programs**: for each one, its signature (with domain type names), preconditions, effects, exceptions, and examples.
- **Why it is shaped this way**: the design reasoning. Do **not** restate what type hints already say.

Signatures should use domain type aliases (`NDice`, `Outcome`) so the code itself reads as the data definitions.

---

## 7. Gates: deterministic checks before every push

A gate is a check that runs automatically and must pass. Prefer a deterministic gate over an instruction whenever the cost is reasonable: an instruction can be forgotten, a gate cannot.

| Gate | Python | TypeScript |
|---|---|---|
| Formatting and lint | ruff | ESLint, Prettier |
| Strict types | mypy / pyright (strict) | `tsc --strict`, no casts or assertions |
| Unit and property tests | pytest, Hypothesis | Vitest/Jest, fast-check |
| End-to-end | (Playwright for Python) | Playwright |
| **Dependency rules** | import-linter (layers / forbidden imports) | dependency-cruiser |
| **Traceability** | the requirement-tag script (§4) | the same script |
| **Docs consistency** | every module has its `.md`; generated diagrams are up to date | the same |

The **dependency-rules gate** is what keeps the module guide true. If the guide says the game rules may not import the drawing code, a rule enforces it, and the build fails the moment someone breaks it.

Run all gates locally before pushing (pre-commit or a single `make check` / `npm run check`), and run them again in CI.

---

## 8. Diagrams as documentation

Write diagrams as **text** (Mermaid inside Markdown). Text diagrams can be read and edited by agents, reviewed in diffs, and rendered by GitHub and VS Code. Image files can't be diffed or edited by agents.

| Question | Diagram | Mermaid type | Lives in |
|---|---|---|---|
| What is inside the system, and what outside? | context diagram | `flowchart` | `dossier.md` §2 |
| How do the data definitions relate? | entity-relationship | `erDiagram` | `docs/spec/data_definitions.md` |
| What states exist, and how do they change? | state diagram (+ the full table) | `stateDiagram-v2` | `docs/spec/data_definitions.md` |
| How does a user reach a goal, including failures? | scenario | `flowchart` | `dossier.md` §9, `tasks/<ID>/design.md` |
| How do modules collaborate in one flow? | sequence | `sequenceDiagram` | `module_guide.md` |
| Which module uses which? | uses hierarchy | `flowchart TD` | `module_guide.md` |
| In what order do we build? | task dependencies | `flowchart LR` | `tasks/backlog.md` |

### Rules
- **A diagram is a view, not a source of truth.** The state *table* is the truth, and the state diagram is drawn from it. The uses diagram must match the actual imports. Where possible, **generate** the diagram from the code (e.g. pydeps for Python imports) and have a gate check that the drawn and generated versions agree.
- One diagram, one question. If a diagram needs a paragraph to explain it, split it.
- Every box in a diagram uses a name defined in the glossary or the data definitions.

### Minimal examples (Snake, from `separation_of_concerns.md` §7)

```mermaid
erDiagram
    GAME ||--|| SNAKE : "contains"
    SNAKE ||--|{ CELL : "occupies, head first"
    GAME ||--|| CELL : "places food on"
```

```mermaid
stateDiagram-v2
    [*] --> PLAYING
    PLAYING --> PAUSED : pause
    PAUSED --> PLAYING : pause
    PLAYING --> DEAD : collision
    DEAD --> PLAYING : restart
```

---

## 9. Stage 5: the task backlog

Agents propose tasks from the scenarios. The human reviews boundaries, dependencies and priority.

```markdown
| Task    | Outcome (what a user can do afterwards) | Requirements | Depends on |
|---------|------------------------------------------|--------------|------------|
| PROJ-01 | …                                        | R-01, R-02   | —          |
| PROJ-02 | …                                        | R-05         | PROJ-01    |
```

A task is **ready** when its outcome can be checked, its scope is small, and its uncertainty is low. Broad tasks are split again before planning.

---

## 10. Stage 6: the task cycle

```mermaid
flowchart LR
    A[Brainstorm] --> P[Plan] --> I[Implement] --> G{Gates green?}
    G -- no --> I
    G -- yes --> R[Review]
    R -- comments --> P
    R -- approved --> M[Merge]
```

1. **Brainstorm** (`docs/tasks/<ID>/design.md`): the scenario being supported, the agreed behaviour, what is excluded, open questions resolved, and any new data definitions or states. If the task changes the SRS or the module guide, that change goes in its own commit first.
2. **Plan** (`docs/tasks/<ID>/plan.md`): affected files, ordered steps, the tests to write first (with their requirement IDs), and the gates that must pass.
3. **Implement**: tests from the plan first, then code, inside the agreed scope only.
4. **Gates**: all of §7, locally.
5. **Review**: the agent is treated as a contributor proposing a change. A fresh reviewer (human or agent) checks it against the design, the SRS and the guidelines. Comments start another plan → implement → gates cycle.
6. **Merge**: only when the human can explain what changed, why it works and its limits, and the gates are green on the latest commit.

No silent plan edits. No weakening of checks to get a green result.

---

## 11. Stage 7: improving the harness and the guidelines

Mistakes found in review are evidence. For each recurring one, choose the cheapest reliable fix, in this order of preference:

1. **A deterministic gate** (a lint rule, a dependency rule, a focused test).
2. **A clearer instruction** in a guideline or `AGENTS.md`.
3. **A note in the logbook**, if it is too rare or too vague for either.

Record each lesson in `agent/logbook.md` with the date, what happened and what changed. General lessons move into `docs/guidelines/`. Project-specific ones stay local.

---

## 12. Repository layout for documentation

```
root/
    AGENTS.md                  ← index: points to guidelines, spec, design, tasks; lists the gates
    dossier.md                 ← the requirements specification (Stage 1); protected once approved
    .github/
        CODEOWNERS             ← protected paths and their owner (§14)
        workflows/check.yml    ← the gates, run on every pull request
    docs/
        guidelines/            ← reusable across projects (this file and its companions)
        spec/
            data_definitions.md
            problem_statement.md
            vnv_plan.md
            traceability.md    ← generated
        design/
            module_guide.md
        tasks/
            backlog.md
            <ID>/design.md
            <ID>/plan.md
        user/                  ← user-facing guide (modularity.md)
    agent/
        logbook.md
    src/<package>/…/<module>.py + <module>.md   ← module interfaces live beside the code
    tests/
```

`AGENTS.md` stays short: it **indexes** the rules, artifacts and gates, and doesn't repeat them.

`docs/guidelines/` is **project-agnostic**: it must be possible to copy the folder into a new project unchanged. Facts about a particular project live in `docs/spec/` and `docs/design/`, never in the guidelines. Examples in the guidelines are labelled as examples and drawn from the worked examples in `separation_of_concerns.md`.

---

## 13. ID conventions

| Prefix | Meaning | Defined in |
|---|---|---|
| `G-` | goal | `dossier.md` |
| `A-` | assumption | `dossier.md` |
| `DD-` | data definition | `docs/spec/data_definitions.md` |
| `R-` | functional requirement | `dossier.md` |
| `NFR-` | non-functional requirement | `dossier.md` |
| `AC-` / `UC-` | anticipated / unlikely change | `dossier.md` |
| `SC-` | scenario | `dossier.md` |
| `M-` | module | `module_guide.md` |
| `<PROJ>-nn` | task | `tasks/backlog.md` |

IDs are never reused or renumbered. A retired item is marked *retired*, with the reason, so old references stay meaningful.

---

## 14. Protecting approved artifacts

Guidelines, the approved dossier, the verification plan and the gate configuration are **protected artifacts**. They are not frozen: Stage 7 exists to improve them. The rule is that **they change only through an explicit, human-approved pull request, never as a side effect of a task.**

No single mechanism enforces this. Use layers, from soft to hard:

| Layer | Mechanism | What it does | Can it be bypassed? |
|---|---|---|---|
| 1. Instruction | `AGENTS.md` lists the protected paths and says: "propose changes in a separate PR; never edit them inside a task" | Most agent mistakes never happen | Yes, an instruction can be ignored |
| 2. Agent permissions | Agent tool settings deny edits to protected paths (in Claude Code: `"deny": ["Edit(/docs/guidelines/**)", "Edit(/dossier.md)", …]` in `.claude/settings.json`; `Edit` rules cover all file-editing tools) | The agent's file tools refuse the edit | Partly: shell commands can still write files, and so can a human |
| 3. Local hook | A pre-commit hook rejects commits that touch protected paths unless explicitly allowed (e.g. an environment variable the human sets) | Catches mistakes before they leave the machine | Yes, with `--no-verify` |
| 4. CI check | A workflow job `protected-paths` fails if a PR touches protected paths without the `protected-change` label; another job runs all the gates | Makes the change *visible* and blocks the merge | No, if the job is a required status check |
| 5. Merge rules (server side) | A ruleset or branch protection on `main`: pull request required, required status checks, **required review from code owners**, no force pushes, no direct pushes | Nothing reaches `main` without the human's approval | Only by an admin with bypass rights |

**Layers 1–3 prevent mistakes. Layers 4–5 enforce the rule.** Anything that runs on the developer's machine can be bypassed by someone with access to it, so real enforcement happens on the server, at merge time.

### CODEOWNERS
```
# .github/CODEOWNERS
/docs/guidelines/   @owner
/dossier.md         @owner
/docs/spec/         @owner
/.github/           @owner
/AGENTS.md          @owner
```
Protect `.github/` too. Otherwise a change could weaken the rules or the workflow that enforces them.

### The solo-developer catch
GitHub does not let you approve your own pull request. If the agent pushes commits **as you**, "required code-owner review" blocks you, and the only way out is an admin bypass, which defeats the purpose. So give the agent **its own identity** (a machine user or a GitHub App with write access but no admin and no bypass rights). The agent opens pull requests; you, as code owner, review and approve them. This matches the delivery cycle: the agent is a contributor, the human is the maintainer.

### Plan notes
Rulesets on private repositories need a paid plan (Pro, Team or Enterprise). On the free plan they're available for public repositories. *Push rulesets* can block pushes that touch specific file paths outright, but only on the Team plan or above for private and internal repositories. On other plans, CODEOWNERS + required review + required status checks give the same guarantee at merge time. Check GitHub's current documentation when you set this up, because plan availability changes.
