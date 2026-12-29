# Data definitions: rlpp

**Status: approved on 2026-12-23.** Owners are modules from the [module guide](../design/module_guide.md).

```mermaid
erDiagram
    CANVAS ||--o{ CANVAS_OBJECT : "has placed"
    CANVAS ||--o| CANVAS_OBJECT : "is holding or has selected"
    CANVAS_OBJECT }o--|| OBJECT_TYPE : "is a"
    CANVAS_OBJECT }o--|| SPRITE : "shows"
    CANVAS ||--|| CONFIG : "is saved as"
    CONFIG ||--o{ SCRIPT : "is exported to"
```

## Problem domain

```
# DD-01. OBJECT_TYPE
# object_type = one of "agent", "wall", "enemy", "food"
# interp. the role of an object in the game
# Each type also has: a list name, a class name in the script, a default sprite,
# and whether it is kept (agent, enemy) or rebuilt (wall, food) when a game resets
# owner: object_types
object_type0 = "agent"      # list "agents",  class Agent, kept
object_type1 = "food"       # list "foods",   class Food,  rebuilt

# DD-02. SCALE_FACTOR
# scale_factor = float
# interp. size of the object relative to its original sprite
# Invariant: > 0. Growing stops once both sides exceed 512 px; shrinking stops once both are under 10 px
# owner: canvas
scale_factor0 = 1.0         # original size
scale_factor1 = 1.21        # two scrolls up (1.1 * 1.1)

# DD-03. CANVAS_OBJECT
# canvas_object = CanvasObject(OBJECT_TYPE, SPRITE_PATH) with center, angle, SCALE_FACTOR
# interp. an object on the canvas. angle is clockwise, in degrees
# Invariants: 0 <= angle < 360
#             the image is DERIVED from the original sprite, SCALE_FACTOR and angle
# owner: canvas

# DD-04. SPRITE_PATH
# sprite_path = str
# interp. where an image is. In a saved project it is inside "images", next to config.json
# Invariant: two different images never share a path
# owner: sprites
sprite_path0 = "./images/agent_0.png"

# DD-05. CONFIG
# config = {list name: [{"position", "angle", "img_path", "object_type", "scale_factor"}, ...]}
# interp. the canvas, saved. The only thing the exporter needs to know about the designer
# Invariant: one key per OBJECT_TYPE, even when its list is empty
# owner: project_store
config0 = {"walls": [], "agents": [], "foods": [], "enemies": []}

# DD-06. SCRIPT
# script = one of "regular" (output.py), "rl" (rl_output.py and Model.py),
#          "llm" (llm_output.py and Brain.py)
# interp. the program given to the student. From then on, the student is its only writer
# owner: exporter
```

## Time and interaction domain

```
# DD-07. TOOL
# tool = one of "" (PLACE), "STAMP", "SELECT", "MOVE"
# interp. what a click on the canvas does
# owner: canvas

# DD-08. CURRENT_OBJECT
# current_object = CANVAS_OBJECT | None
# interp. the object in hand (follows the cursor, not placed yet) or the one selected (already placed)
# This is transitional information: an object in hand is in no list until it is put down
# owner: canvas
```

What the program does today. **Bold** cells are bugs or doubtful behaviour. Turn, Trash and scrolling do the same with every tool.

| Tool \ Event | pick a sprite | click, object in hand | click, object selected | click, no current object | press Escape or Select |
|---|---|---|---|---|---|
| PLACE | hold a new one | put it down, hands empty | cannot happen: selecting needs SELECT | ignored | → SELECT, drop it |
| STAMP | → PLACE, hold a new one | put it down, hold a copy **without its scale (RLPP-04)** | **added to the list twice (RLPP-04)** | ignored | → SELECT, drop it |
| SELECT | → PLACE, hold a new one | cannot happen: SELECT empties the hand | select what is under the cursor, or nothing | select what is under the cursor, or nothing | deselect |
| MOVE | → PLACE, hold a new one | **freezes it without adding it to a list, so it is lost** | pick it up, or put it down | ignored | → SELECT, deselect |

| Event | current object | no current object |
|---|---|---|
| Turn | turn it 90° clockwise | ignored |
| Trash | placed: remove it, → SELECT. **In hand: nothing happens** | ignored |
| Scroll over the canvas | change its scale by 10% | ignored |

## Exported game

These names are taught in the book (A-02).

```
# DD-09. GAME_OBJECT
# game_object = GameObject(position, angle, object_type, img_path, scale_factor)
# interp. the body of anything in the game: x, y, dx, dy, angle, image, rect
# Behaviour about the object itself lives here or in its subclass

# DD-10. GAME_MANAGER
# game_manager = GameManager()
# interp. the world: every list of objects, and the loop
# Behaviour that involves more than one object lives here
# Invariant: agents and enemies survive reset(); walls and foods are rebuilt

# DD-11. AGENT and its brain
# agent = Agent(GAME_OBJECT) with memory, model and trainer
# interp. a body that senses, decides and learns
# Senses and "prepare to feed into the model" methods live here, written by the student
# Invariants: len(get_state()) == WORLD_STATES, len(action) == ACTION_STATES

# In the "llm" script the brain is an LLM_BRAIN(RULES, ACTIONS, MODEL): it doesn't learn, so it has
# no memory and no trainer, and get_state() returns a STATE = {name of the fact: value}, for the model to read.
# Invariant for both brains: get_action(state) returns a one-hot action

# DD-12. TRANSITION
# transition = (state, action, reward, next_state, done)
# interp. one remembered step. Invariant: action is one-hot, e.g. [0, 1, 0]
```
