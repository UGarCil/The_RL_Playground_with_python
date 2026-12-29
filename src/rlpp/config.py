"""Settings shared by the modules: where the resources are, and default sizes. See config.md."""
import os

# DD. SCREEN
# screen = (int, int)
# interp. width and height of the canvas, in pixels. The exported scripts use the same size
SCREEN = (640, 480)

# DD. RES
# res = int
# interp. which folder of resources/ the default sprites come from (res_16, res_32, ...)
RES = 32

PACKAGE_PATH = os.path.dirname(__file__)
RESOURCES_PATH = os.path.join(PACKAGE_PATH, "resources", f"res_{RES}")
ICONS_PATH = os.path.join(PACKAGE_PATH, "resources", "icons")

# How much one step of the mouse wheel changes the scale of an object
SCALE_STEP = 0.1
# Objects stop growing when both sides are over MAX_SIDE, and stop shrinking when both are under MIN_SIDE
MAX_SIDE = 512
MIN_SIDE = 10
