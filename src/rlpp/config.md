# config

**Purpose:** keep the settings that several modules share in one place.

## Introduction
A setting such as the canvas size is used by the drawing, and a resource path by the tabs. If each module kept its own copy, they could disagree. This module hides where the resources are and which default sizes were chosen (AC-08).

## Data definitions
`SCREEN`, `RES`, the resource paths, and the limits for scaling (`SCALE_STEP`, `MAX_SIDE`, `MIN_SIDE`). They are constants: nothing changes them while the program runs.

The exported templates have their own `SCREEN`, because a script doesn't import rlpp. If you change one, change the other.

**Uses:** nothing.
