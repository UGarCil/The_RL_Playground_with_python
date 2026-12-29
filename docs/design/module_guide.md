# Module guide: rlpp

**Status: approved on 2026-12-23.** The code follows this structure since RLPP-02, and `tests/test_architecture.py` enforces it.

## 1. Why it was split

Before RLPP-02:

| File | Holds | Problem |
|---|---|---|
| `constants.py` | settings, canvas objects, tools, drawing to Qt, file dialogs, saving | Six reasons to change in one file |
| `mainUI.py` | the window layout, sprite resizing, buttons | Generated code edited by hand, so generating it again would lose the edits |
| `rlpp_designer.py` | event wiring | Refers to buttons by number, one line per object type |
| `processor.py`, `rl_processor.py` | config to script | Nearly the same code twice |

Adding an object type meant editing all of these and both templates. Now it means one module and the templates.

## 2. Modules

| ID | Module | Kind | Secret | Service | Requirements | Hides |
|---|---|---|---|---|---|---|
| M-01 | `config` | environment | Where resources are and the default sizes | Named settings | NFR-01 | AC-08 |
| M-02 | `object_types` | behaviour | Which object types exist | The type table (DD-01) | R-01 | AC-01 |
| M-03 | `sprites` | environment | The image library, and how files are named | Import, resize and copy images | R-04, R-11 | AC-06 |
| M-04 | `canvas` | behaviour | How the tools change the canvas | Pick, click, turn, scale, remove, draw | R-01, R-02, R-03 | AC-07 |
| M-05 | `project_store` | software decision | The layout of `config.json` | Save and load a canvas | R-04, R-13 | AC-02 |
| M-06 | `exporter` | behaviour | The text of the scripts | `export(config_path, kind)`, and which files it would replace | R-05 to R-10 | AC-03 |
| M-07 | `brain` templates | software decision | How an agent learns, or how a language model is asked | `Model.py`, `Brain.py` | R-07, G-05 | AC-04 |
| M-08 | `designer` | environment | Qt | The window, its dialogs and the menus | R-01, R-08, R-09, R-13 | AC-05 |

- `exporter` never opens a dialog. It reports which files already exist, and `designer` asks the student. This keeps it usable from a script and testable without a screen.
- `rlpp.processor.map_json` and `rlpp.rl_processor.map_json` stay as one-line calls to `exporter` (R-10).
- AC-04: the boundary between an agent and its brain is `get_action(state)`, which returns an action array (RLPP-09). Each kind of brain has its own script, because a brain that learns also needs the training calls and a language model needs its state in words. The classes that don't depend on the brain are written once, in templates that both scripts share.

## 3. Uses

```mermaid
flowchart TD
    main[main.py] --> designer
    designer --> canvas & project_store & exporter & sprites & object_types & config
    project_store --> sprites & object_types
    exporter --> object_types
    exporter -. fills in .-> brain[brain template]
    canvas --> object_types & config
    sprites --> config
```

There are no cycles, and only `designer` imports Qt.

One arrow is allowed but not used yet: `project_store` → `object_types` arrives with RLPP-08.

## 4. Ownership

| State | Single writer |
|---|---|
| Placed objects, current object, tool | `canvas` |
| Cursor position | `canvas`, told by `designer` |
| `config.json` and `images/` | `project_store` |
| Exported script | `exporter` once, then the student |

## 5. Layout

```
src/rlpp/
    config.py, object_types.py
    canvas/  sprites/  project_store/  exporter/  designer/     each with <module>.py and <module>.md
    processor/, rl_processor/      kept for the book (R-10)
    rlpp_designer.py               kept as the entry point of the rlpp_designer command
    resources/
examples/snake/
tests/
main.py
```
