# -*- coding: utf-8 -*-
# Copyright (C) 2022 Prover Technology, all rights reserved

"""
Add vertical arrows to certain layout objects.
"""

# --------------------------------------------------------
# Imports
# --------------------------------------------------------

import UtilityAPI
import LCFTableAPI
import LayoutEditorAPI
import RailyardFactory as RF

from PredefinedAttributes import (
    ATTRIBUTE_PROJECT_TREE_PATH,
    ATTRIBUTE_DIRECTION_LEG,
    ATTRIBUTE_BENT_LEG,
    ATTRIBUTE_HIGHLIGHTING_COLOR,
    ATTRIBUTE_X,
    ATTRIBUTE_Y,
    ATTRIBUTE_ROTATION,
)

from ir_kavach.lcf.geotypes import (
    resolve_union_type,
    RY_SIGNAL_TYPES,
)
from ..common import ATTRIBUTE_SOURCE_SIGNAL

from iLock_Geography.geo_algorithms import (
    isPositive
)
# --------------------------------------------------------
# Helpers
# --------------------------------------------------------


# --------------------------------------------------------
# Interface
# --------------------------------------------------------


def generate(railyard, table_storage):
    # Add position arrows for track objects
    ARROW_OBJECTS = (
        RY_SIGNAL_TYPES +
        ["g_tag_normal_before_signal"] +
        ["g_bslb", "g_stop_board"]
    )

    i = 1
    for n in railyard.Graph.Nodes:
        for o in [o for o in n.Objects]:
            if o.Subtype in ARROW_OBJECTS:
                nx = n.X
                ny = n.Y

                # Create arrow
                arrow = RF.GenericInsideObject("g_position_arrow", f"arrow_{i}")
                i += 1
                arrow[ATTRIBUTE_PROJECT_TREE_PATH] = "Arrows"
                arrow[ATTRIBUTE_X] = str(nx)
                arrow[ATTRIBUTE_Y] = str(ny)
                n.Objects.Add(arrow)
                break
