#
# Copyright (C) 2014 Prover Technology, All Rights Reserved
#

# ------------------------------------------
# Imports
# ------------------------------------------

"""
Generation of railyard delimiters
"""

from PredefinedAttributes import (
    ATTRIBUTE_PROJECT_TREE_PATH)

from iLock_Geography.geo_algorithms import (
    inObjIter,
    generateMissingTrackCircuits)

from geotypes import (
    RY_AREA_TYPES,
    RY_DELIMITER_TYPES)

import RailyardFactory as RF

# ------------------------------------------
# Utility function
# ------------------------------------------


def _create_track_circuit_delim(node, obj_name, obj_type):
    attributes = {
        ATTRIBUTE_PROJECT_TREE_PATH: "%s" % ('/'.join(
            ['Design', 'Delimiters']))
    }
    obj = RF.GenericInsideObject(obj_type, obj_name)
    for attr, val in attributes.items():
        obj[attr] = val
    node.Objects.Add(obj)


def add_virtual_tcs(railyard, delim_obj_types):
    new_areas = generateMissingTrackCircuits(
        railyard,
        TCTypes=["g_area_track_circuit"],
        delimUserTypes=delim_obj_types,
        virtualTCType="g_area_track_circuit",
        namer=None,
        areaRestriction=None)

    # Set project tree attribute for each virtual track circuit,
    # and add the virtual track circuit to the railyard
    for area in new_areas:
        area[ATTRIBUTE_PROJECT_TREE_PATH] = (
            'Design/Generated/Virtual TCs')
        railyard.Areas.Add(area)

# ------------------------------------------
# Interface
# ------------------------------------------


def ensure_track_circuit_delimiters(railyard, area_types, delim_type):
    """
    Add a delimiter object of the provided type `delim_type` to
    nodes that separate areas of the provided list of area types
    (`area_types`), unless such an object already exists in the node.
    """
    assert type(delim_type) == str
    assert type(area_types) == list

    nis = set()
    for area in railyard.Areas:
        if area.Subtype not in area_types:
            continue
        for node_index in area.BorderIterator:
            nis.add(node_index)

    cnt = 0
    for node_index in nis:
        node = node_index.Node
        if not any([obj.Subtype == delim_type for obj in node]):
            cnt = cnt + 1
            _create_track_circuit_delim(
                node,
                'tc_delim_obj_type-%s' % cnt,
                delim_type)


def generate(railyard):
    # --------------------------------------------------------
    # Add track circuit delimiter objects to nodes separating
    # track circuit areas
    # --------------------------------------------------------
    ensure_track_circuit_delimiters(
        railyard, RY_AREA_TYPES, "g_delim_track_circuit")
    # --------------------------------------------------------
    # If there are edges in the railyard that are not included
    # in a track circuit, add a "virtual track circuit"; this
    # is the same type, but the name is a default name.
    # --------------------------------------------------------
    #add_virtual_tcs(railyard,
    #                ["g_delim_track_circuit", "g_end_safe"])

    # --------------------------------------------------------
    # Add track circuit delimiter objects to nodes separating
    # track circuit areas again, since new track circuits may
    # have been added by the above add_virtual_tcs() call
    # --------------------------------------------------------
    ensure_track_circuit_delimiters(
        railyard, RY_AREA_TYPES, "g_delim_track_circuit")

    # --------------------------------------------------------
    # Set project tree attribute for all delimiter objects
    # --------------------------------------------------------
    for delim_type in RY_DELIMITER_TYPES:
        _main(railyard, [delim_type])


def _main(railyard, delim_types):
    """
    Set project tree path for delimiter objects
    in the railyard (of provided delimiter types).
    """
    assert type(delim_types) == list

    objs = [obj for obj in inObjIter(railyard) if
            obj.Subtype in delim_types]
    for obj in objs:
        obj[ATTRIBUTE_PROJECT_TREE_PATH] = 'Design/Delimiters'
