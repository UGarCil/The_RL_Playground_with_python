# exporter

**Purpose:** turn a saved project into a Python script that the student completes.

## Introduction
This is the bridge between drawing and programming. A template has the parts that every game shares, with marks such as `<<embed_game_objects>>` where the objects go. The exporter writes the code for the objects and puts it in place of the marks.

There are three kinds of script: a plain game (`REGULAR`), agents that learn (`RL`), and agents that ask a language model in LM Studio (`LLM`). They share every step except how the lists are grouped. In a script with agents, agents and enemies are created once, so agents keep what they learned. Walls and food are built again in every game.

The script starts by moving to its own folder, so it finds its images wherever it is run from.

The two kinds with agents differ only in the brain, so the classes that don't depend on it (`GameObject`, `Wall`, `Food`, `Enemy`) are in their own templates, `game_object.txt` and `other_objects.txt`. The brain goes in its own file: `Model.py` learns, and `Brain.py` asks LM Studio. Both choose an action array such as `[0,1,0]`.

After the export, the script belongs to the student. Exporting again **replaces** the files. `existing_scripts` says which ones, and the designer asks the student before going on (R-09). The exporter never opens a dialog, so it also works without a screen.

## Data definitions
`SCRIPT` is DD-06 in [data_definitions.md](../../../docs/spec/data_definitions.md). `SCRIPT_FILES` says which files each kind writes, and from which template.

## Atomic algorithms
- **object_code**: one object → one line of code.
- **list_code**: one list → its lines of code.
- **lists_code**, **names_code**: every list → its code, and its names.
- **is_kept**: whether a list survives the reset of a game.
- **read_template**: the text of one template.
- **script_paths**, **existing_scripts**: where the files go, and which of them are already there.

## Compound algorithms

```mermaid
flowchart LR
    J[(config.json)] --> B[regular_blocks or agent_blocks]
    B --> R[replace the marks]
    T[(templates)] --> R
    R --> S[(scripts)]
```

- **regular_blocks**, **agent_blocks**: the code for each mark of a template.
- **export**: reads, fills in the templates, and writes the files.

`rlpp.processor.map_json` and `rlpp.rl_processor.map_json` call `export`, as the book teaches (R-10).

**Uses:** [object_types](../object_types.md).
