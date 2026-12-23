# canvas

**Purpose:** hold the game being drawn, and apply the editing tools to it.

## Introduction
The student builds a scene by picking sprites and clicking. The canvas remembers what is placed, what is in hand and which tool is active, and decides what each click means. It knows nothing about windows or files, so every rule can be tested without a screen.

It is the only writer of its state. The designer sends requests (`click`, `turn_current`) and never changes an object itself.

## Data definitions
`CANVAS_OBJECT` (DD-03), `TOOL` (DD-07) and `CURRENT_OBJECT` (DD-08) are in [data_definitions.md](../../../docs/spec/data_definitions.md), with the full table of what each tool does. Two of its cells are known bugs (RLPP-04).

The image of an object is always rebuilt from the original sprite. Changing the already changed image would lose quality at every step.

## Atomic algorithms
- **CanvasObject**: `turn`, `scale`, `follow` the cursor, `draw`, and `to_dict`.
- **select_at_cursor**: finds the first object under the cursor.
- **put_down**: adds the object in hand to its list. With the stamp, it takes a copy in hand.
- **remove_current**: takes the selected object out of its list.

## Compound algorithms
- **click** chooses between selecting, moving and putting down:

```mermaid
flowchart LR
    C[click] --> T{tool}
    T -- SELECT --> S[select_at_cursor]
    T -- MOVE --> M[pick up or let go]
    T -- PLACE or STAMP --> P[put_down]
```

- **render** draws every placed object, then the current one on top.
- **to_config** describes the scene as a CONFIG, ready to be saved.

**Uses:** [config](../config.md), [object_types](../object_types.md).
