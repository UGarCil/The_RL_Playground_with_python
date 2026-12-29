# sprites

**Purpose:** read, resize and copy the images of the game.

## Introduction
Students bring their own images, and a saved project needs its own copies. This is the only module that knows OpenCV and how the copies are named (AC-06).

## Data definitions
`SPRITE_PATH` is DD-04 in [data_definitions.md](../../../docs/spec/data_definitions.md).

## Atomic algorithms
- **fit_size**: the size at which an image is imported.
- **read_image**, **write_image**: like the ones of OpenCV, but they also work in folders with accents on Windows. A file that is not an image raises an error that says so.
- **free_name**: gives a file name that is not used yet (`ship.png`, then `ship_2.png`).
- **copy_sprite**: copies an image exactly as it is.

## Compound algorithms
- **import_sprite**: reads an image, fits its size, and saves the result (`car.png` becomes `car_32.png`) in a temporary folder. The folder of the student is not touched, and the temporary one is removed when the designer closes.

**Uses:** [config](../config.md).
