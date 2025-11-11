# {copyright_header}
"""
Various checks that can be called from other scripts.
"""


# --------------------------------------------------------
# Imports
# --------------------------------------------------------

import sys

import UtilityAPI
from PredefinedAttributes import ATTRIBUTE_POSITIVE_DIRECTION, VALUE_TRUE

from ilock_utils.checks import (
    check_argument_variable_names,
    check_cardinality,
)

from iLock_Geography.geo_algorithms import ObjectIter

from .lcf.geotypes import RY_USER_PLACED_DISTANCE_OBJECT_TYPES


def check_direction_arrows(railyard):
    direction_objects = []
    for aux in railyard.AuxiliaryObjects:
        if aux.Subtype == "g_direction":
            direction_objects.append(aux)
    if len(direction_objects) != 2:
        UtilityAPI.LogError("The railyard should contain exactly two "
                            "direction arrows (of type g_direction).")
        sys.exit()
    directions = [obj[ATTRIBUTE_POSITIVE_DIRECTION] for obj in
                  direction_objects]
    if directions.count(VALUE_TRUE) != 1:
        UtilityAPI.LogError("Exactly one direction arrow should be pointing "
                            "right (positive direction).")
        sys.exit()


def check_objects_in_lines(railyard):
    """
    Check that all user-placed distance objects (except GenericOutside ones)
    belong to line paths.
    """

    all_objects = []
    line_objects = []
    for node in railyard.Graph.Nodes:
        for obj in node.Objects:
            if obj.Subtype in RY_USER_PLACED_DISTANCE_OBJECT_TYPES:
                all_objects.append(obj)
    for p in railyard.Paths:
        if p.Subtype == "g_line":
            for obj in ObjectIter(p):
                if obj.Subtype in RY_USER_PLACED_DISTANCE_OBJECT_TYPES:
                    line_objects.append(obj)
    errors = False
    for obj in all_objects:
        if obj not in line_objects:
            UtilityAPI.LogError("%s is not present in any line path, so its "
                                "distance may not be correctly loaded. Make "
                                "sure that the line paths are drawn in "
                                "agreement with the rows in the excel file." %
                                obj.Name)
        errors = True
    if errors:
        sys.exit()


def main(railyard):
    check_argument_variable_names()
    check_cardinality()
    check_objects_in_lines(railyard)
