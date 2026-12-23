# rlpp dossier (requirements)

**Status: approved on 2026-12-23.** It now changes only through an explicit, human-approved change.

Data definitions live in [data_definitions.md](docs/spec/data_definitions.md), modules in [module_guide.md](docs/design/module_guide.md), and the order of work in [backlog.md](docs/tasks/backlog.md).

## 1. Introduction and goals

rlpp lets students draw a game on a canvas and get a working pygame script from it. The script can include agents that learn. Students then spend their time on the rules of *their* game, not on setup.

| ID | Goal |
|---|---|
| G-01 | A student goes from a drawing to a running script without writing setup code. |
| G-02 | The exported script is a readable, single-file HtDP template that the student completes. |
| G-03 | An agent's senses and actions are easy to change, so students can explore what an agent needs to know. |
| G-04 | Finished examples show how the package is used in different games. |
| G-05 | Other kinds of brain, such as a local language model, can replace the default one. |

## 2. Scope and context

```mermaid
flowchart LR
    U([Student]) -->|draws, exports| D[rlpp designer]
    F[(Sprite images)] --> D
    D --> P[(Project folder:<br/>config.json, images, script)]
    U -->|adds the rules| P
    P -->|runs with| T[pygame + PyTorch]
```

The designer and the exporter are inside the system. The exported script belongs to the student once it is written, and it doesn't import rlpp.

## 3. Assumptions

| ID | Assumption |
|---|---|
| A-01 | Students build small games. One exported file is easier for them than several. |
| A-02 | The book (branch `gh-pages`) teaches the names in the exported script, so renaming them breaks its chapters. |
| A-03 | Students run the script from the project folder. |

## 4. Information domain

See [data_definitions.md](docs/spec/data_definitions.md): DD-01 to DD-06 (problem), DD-07 and DD-08 (time and interaction), DD-09 to DD-12 (exported game).

## 5. Functional requirements

| ID | The system shall… | Goals | Data | State |
|---|---|---|---|---|
| R-01 | place an object of any OBJECT_TYPE on the canvas | G-01 | DD-01, DD-03 | done |
| R-02 | scale and turn an object, saving exactly the scale and angle shown | G-01 | DD-02, DD-03 | done |
| R-03 | select, move, copy (stamp) and remove objects, as the state table in DD-07 says | G-01 | DD-07 | two bugs |
| R-04 | save the canvas and a copy of every sprite used, without mixing up sprites | G-01 | DD-05 | one bug |
| R-05 | export a script that shows the same scene as the canvas and closes without errors | G-01, G-02 | DD-06 | done |
| R-06 | give exported objects a body that turns, and that resets without losing what was learned | G-03 | DD-09, DD-10 | done |
| R-07 | give each exported agent its own brain that learns, and that can be saved and loaded | G-03 | DD-11 | done |
| R-08 | create the script directly from the Export menu, with no helper `.py` written by the student | G-01 | DD-06 | planned |
| R-09 | ask before replacing a script that already exists, and leave it untouched if the student declines | G-02 | DD-06 | planned |
| R-10 | keep `map_json(path)` working in both processors, as the book teaches | G-02 | DD-06 | done |
| R-11 | export sprite paths that still work when the project folder is moved or shared | G-04 | DD-04 | planned |
| R-12 | include a completed Snake example that follows chapters 5 and 6 of the book | G-04 | – | planned |
| R-13 | start a new canvas and load a saved one from the File menu (both items exist but do nothing today) | G-01 | DD-05 | planned |

## 6. Non-functional requirements

| ID | Requirement | Measure |
|---|---|---|
| NFR-01 | Installing gives a working designer | The built wheel contains every template and sprite, and the window opens on Windows with Python 3.12 |
| NFR-02 | The core can be tested without a screen | The whole test suite runs headless |
| NFR-03 | The exported RL script doesn't slow training by default | `FPS = 0` in the template |

## 7. Anticipated changes

| ID | Likely change |
|---|---|
| AC-01 | The object types: names, default sprites, or a new type |
| AC-02 | The format of `config.json` |
| AC-03 | The text of the exported scripts |
| AC-04 | The learning method or kind of brain (Double DQN, PPO, a language model) |
| AC-05 | The GUI toolkit or the layout of the window |
| AC-06 | The image library, or how sprites are resized |
| AC-07 | The editing tools and what they do |
| AC-08 | Screen size, default sprite resolution and resource paths |

## 8. Unlikely changes

| ID | Treated as fixed |
|---|---|
| UC-01 | The exported game uses pygame. |
| UC-02 | The student's game is a single script, plus `Model.py` for agents. |
| UC-03 | The library doesn't merge a new export into a student's edited script. |
| UC-04 | Senses specific to one game (such as antennae) are written by the student, not included in the template. |

## 9. Scenarios

**SC-01: export for AI agents (planned: R-08, R-09)**

```mermaid
flowchart TD
    A[Student chooses Export > As AI agents] --> B{Picked where to save?}
    B -- cancelled --> Z[Nothing is written]
    B -- yes --> C{Script already there?}
    C -- no --> E[Write config, images and script]
    C -- yes --> D{Replace it?}
    D -- no --> Z
    D -- yes --> E
    E --> F[Say which file to run]
```

**SC-02: improve an agent's senses.** The student edits `get_state` and `WORLD_STATES`, runs the script and compares the learning. rlpp isn't involved.

## 10. Decisions

Open questions settled by the human on 2026-12-23:

1. **R-11, sprite paths.** Scripts and `config.json` use `./images/<name>`, relative to the project folder.
2. **R-09, declining.** If the student declines to replace a script, nothing is written, not even `config.json`.
3. **R-09, `Model.py`.** One question covers `rl_output.py` and `Model.py` together.

## 11. Glossary

- **Canvas**: the drawing area of the designer.
- **Export**: turn the canvas into a script.
- **Brain**: an agent's model and trainer.
- **Senses**: what `get_state` returns.
- **Post-template code**: what the student adds after exporting.
