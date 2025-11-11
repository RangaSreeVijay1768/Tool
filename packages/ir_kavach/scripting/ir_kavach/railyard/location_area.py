#
# Copyright (C) 2014 Prover Technology, All Rights Reserved
#

"""
Generate the project location
"""

# --------------------------------------------------------
# Imports
# --------------------------------------------------------

from collections import defaultdict

from PredefinedAttributes import (
    ATTRIBUTE_HIGHLIGTING_COLOR,
    ATTRIBUTE_PROJECT_TREE_PATH)

from iLock_Geography.geo_algorithms import (
    inObjIter,
    generateArea,
    createArea)

from geotypes import (
    RY_DELIMITER_DIRECTED_TYPES,
    RY_OBJECT_TYPES)


# --------------------------------------------------------
# Constants
# --------------------------------------------------------

# Color used in Prover iLock highlighting of location area
LOC_AREA_COLOR = "Yellow"

# --------------------------------------------------------
# Utility functions
# --------------------------------------------------------


def _group_location_id_objects(objs):
    """
    Return a dictionary mapping a string to a list
    of location objects.
    common prefix that ends with the string '__',

    :param objs: list of GENERIC_INSIDE railyard objects
    :type objs: list
    :returns: dictionary mapping name to list of objects
    :rtype: dict
    """
    tmp = defaultdict(list)
    for obj in objs:
        name = obj.Name
        parts = name.split('__')  # e.g., WR1__a, WR1__b, WR2, WR3
        if len(parts) > 1:
            common_prefix = parts[0]
            tmp[common_prefix].append(obj)
        else:
            tmp[name].append(obj)

    return tmp

# --------------------------------------------------------
# Interface
# --------------------------------------------------------


def generate(railyard):
    _generate(railyard)


def _generate(railyard):
    def _obj2area(railyard, obj, area_name):
        assert railyard
        assert obj
        assert area_name
        return createArea(
            "g_cbi_area", area_name,
            nodes=railyard.RailyardObjectToNodes(obj),
            edges=None)

    def _naming_cb(obj):
        return obj.Name + ':area'

    def _compute_geography_parameters(key, values):
        # new_name
        new_name = '%s_area' % key

        # nodes, edges
        areas = [(_obj2area(railyard, obj, _naming_cb(obj)),
                  obj) for obj in values]
        if len(areas) == 0:
            return

        nodes, edges, names = set(), set(), []
        for area, obj in areas:
            # Save
            names.append(area.Name)
            nodes = nodes | set(area.Nodes)
            edges = edges | set(area.Edges)
            # Remove
            railyard.Areas.Remove(area)

        return (new_name, nodes, edges, obj)

    objs = [id_obj for id_obj in inObjIter(railyard) if
            id_obj.Subtype in RY_OBJECT_TYPES]
    _group = _group_location_id_objects(objs).items()

    for _key, _values in _group:
        new_name, nodes, edges, obj = _compute_geography_parameters(_key,
                                                                    _values)

        exp_area = generateArea(subtype='g_cbi_area',
                                name=new_name,
                                graph=railyard.Graph,
                                delimUserTypes=RY_DELIMITER_DIRECTED_TYPES,
                                nodes=nodes,
                                edges=edges)
        exp_area[ATTRIBUTE_HIGHLIGTING_COLOR] = LOC_AREA_COLOR

        exp_area[ATTRIBUTE_PROJECT_TREE_PATH] = '/'.join(
            [obj[ATTRIBUTE_PROJECT_TREE_PATH], obj.Name,
             "CBI_AREA"])

        railyard.Areas.Add(exp_area)
