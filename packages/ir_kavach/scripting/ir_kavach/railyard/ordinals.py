#
# Copyright (C) 2014 Prover Technology, All Rights Reserved
#

"""
Generate ordinals based on paths in railyard.
"""

# --------------------------------------------------------
# Imports
# --------------------------------------------------------

from ..lcf.geotypes import (
    RY_ORDINAL_TYPE,
    RY_AREA_TYPES)

from iLock_Geography.geo_util import (
    createOrdinalRange)

from iLock_Geography.geo_algorithms import (
    areaIter)

# --------------------------------------------------------
# Utility functions
# --------------------------------------------------------


def _create_ordinals(railyard, area_types, path_types, geo_type):
    """
    Create ordinal numbers (represented by instances
    of the provided PiSPEC class name geo_type) based on
    the maximum length of paths in the railyard (in terms of
    areas that the paths intersect).

    Build ordinal numbers based on the maximum number of
    areas (of type in area_types) in paths registered in the
    railyard (of type in path_types).

    If path_types is None, all paths are used.
    """
    assert type(geo_type) == str
    assert path_types is None or type(path_types) == list
    assert type(area_types) == list
    for item in area_types:
        assert type(item) == str

    # Iterator over the areas in a path p
    def area_iter(p):
        return areaIter(p, railyard, area_types)

    max_len = 0
    for path in railyard.Paths:
        if (path_types is not None and
                path.Subtype not in path_types):
            continue

        path_len = len(list(area_iter(path)))
        if path_len > max_len:
            max_len = path_len

    if max_len == 0:
        return

    proj_tree_path = "Auxillary/Ordinals"
    createOrdinalRange(geo_type, max_len, railyard, proj_tree_path)


# --------------------------------------------------------
# Interface
# --------------------------------------------------------

def generate(railyard, table_storage):
    """
    Generate ordinals based on all paths in the railyard.
    """
    _create_ordinals(railyard,
                     area_types=RY_AREA_TYPES,  # update as needed..
                     path_types=None,           # None: all paths in railyard
                     geo_type=RY_ORDINAL_TYPE)
