# sprites

**Purpose:** read, resize and copy the images of the game.

## Introduction
Students bring their own images, and a saved project needs its own copies. This is the only module that knows OpenCV and how the copies are named (AC-06).

## Data definitions
`SPRITE_PATH` is DD-04 in [data_definitions.md](../../../docs/spec/data_definitions.md).

## Atomic algorithms
- **fit_size**: the size at which an image is imported.
- **copy_sprite**: saves a copy of an image in a folder, with the same name.

## Compound algorithms
- **import_sprite**: reads an image, fits its size, and saves a copy next to the original (`car.png` becomes `car_32.png`).

## Known limits (RLPP-03)
- Two images with the same name overwrite each other in a project.
- OpenCV can't use paths with accents on Windows.

**Uses:** [config](../config.md).
