# object_types

**Purpose:** say which kinds of object exist: walls, agents, food and enemies.

## Introduction
Every other module needs to know something about the types: the designer needs a tab for each one, the canvas a list, and the exporter a class name. This table is the only place that knows them all (AC-01).

**To add a type:** add a row to `OBJECT_TYPES`, its class to the two script templates in `exporter/templates/`, and a default sprite.

## Data definitions
`OBJECT_TYPE` is DD-01 in [data_definitions.md](../../docs/spec/data_definitions.md). The order of `OBJECT_TYPES` matters: it is the order of drawing, so the last type appears on top. The order of the tabs is separate (`tab_position`).

## Atomic algorithms
- **types_by_tab**: sorts the types as their tabs appear.
- **type_of_list**: finds the type of a list in `config.json`. Lists edited by hand, such as `my_walls`, also match. An unknown name gives `None`, and the exporter then writes an empty list.

**Uses:** [config](config.md).
