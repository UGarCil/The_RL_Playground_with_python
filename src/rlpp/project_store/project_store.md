# project_store

**Purpose:** save a canvas as a folder that has everything the game needs.

## Introduction
A project is a `config.json` and an `images` folder. This module hides that layout (AC-02). The exporter reads the json file without knowing how the canvas works.

It receives a CONFIG and returns a path. It doesn't change the canvas, which has a single writer.

## Data definitions
`CONFIG` is DD-05 in [data_definitions.md](../../../docs/spec/data_definitions.md).

## Atomic algorithms
- **name_sprites**: gives each different sprite its own file name, so two images called `0.png` don't overwrite each other.

## Compound algorithms
- **save_project**: copies the sprites, makes every object point to its copy as `./images/<name>`, and writes the json file. The paths are relative, so the folder can be moved or shared.

**Uses:** [sprites](../sprites/sprites.md).
