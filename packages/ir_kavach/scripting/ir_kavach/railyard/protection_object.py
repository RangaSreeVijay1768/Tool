#
#
# Copyright (C) 2014 Prover Technology, All Rights Reserved
#

"""
Utility functions for protection objects (used as callback functions,
typically).
"""

# --------------------------------------------------------
# Imports
# --------------------------------------------------------

from PredefinedAttributes import (
    ATTRIBUTE_DIRECTION_LEG)


# --------------------------------------------------------
# Interface functions
# --------------------------------------------------------

def is_prot_obj(obj, in_index, _railyard,
                signal_types=None,
                point_types=None):
    """
    Callback for protection area generation; returns
    True if obj is (can be) a protection object in the
    node given by in_index (a node index).

    * obj has to be of signal or point type.
    * obj's sub type has to be in signal_types or in point_types.
    """
    if signal_types is None:
        signal_types = []
    if point_types is None:
        point_types = []
    if obj.Subtype in point_types:
        # trailing point
        return in_index in (1, 2)
    elif obj.Subtype in signal_types:
        # opposing main signal
        return int(obj[ATTRIBUTE_DIRECTION_LEG]) == in_index

    return False
