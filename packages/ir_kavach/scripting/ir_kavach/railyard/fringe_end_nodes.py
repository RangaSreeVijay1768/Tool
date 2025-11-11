#
# Copyright (C) 2013-2014 Prover Technology, All Rights Reserved
#
# --------------------------------------------------------
# Imports
# --------------------------------------------------------

"""
Generate fringe end nodes
"""

import RailyardFactory as RF
from PredefinedAttributes import (
    ATTRIBUTE_PROJECT_TREE_PATH,
    ATTRIBUTE_X,
    ATTRIBUTE_Y)

from geotypes import RY_AREA_TYPES

# --------------------------------------------------------
# Constants
# --------------------------------------------------------

ROUTE_FRINGE_ENTRY = "g_sig_fringe_entry"
ROUTE_FRINGE_EXIT = "g_sig_fringe_exit"


def generate(railyard):
    """
    Create two end node fringe objects at each end node of the rail yard.
    ROUTE_FRINGE_ENTRY is used as start objects of main routes.
    ROUTE_FRINGE_EXIT is used as end objects of main routes.
    """

    def get_name_for_fringe(node):
        """Name the fringe with the track circuit next to it or just return None.
        """
        obj_name = None
        for edge in railyard.Graph.Edges:
            for node_index in edge.NodeIndices:
                if node is node_index.Node:
                    tracks = [
                        a for a in railyard.EdgeToAreas(edge)
                        if a.Subtype in RY_AREA_TYPES]
                    assert len(tracks) <= 1
                    obj_name = "{}" + tracks[0].Name if len(tracks) == 1 \
                               else None
                    break
        return obj_name

    all_end_nodes = [
        node for node in railyard.Graph.Nodes
        if node.Degree == 1
    ]
    attributes = [
        (ATTRIBUTE_PROJECT_TREE_PATH,
         "%s" % '/'.join(['Design', 'Fringe']))]

    for i, node in enumerate(all_end_nodes):
        obj_name = get_name_for_fringe(node)

        obj_name_en = 'FringeEntry{}'.format(i) if obj_name is None else \
                      obj_name.format('FringeEntry')
        obj_name_ex = 'FringeExit{}'.format(i) if obj_name is None else \
                      obj_name.format('FringeExit')
        obj = RF.GenericInsideObject(
            ROUTE_FRINGE_ENTRY,   # geo_type
            obj_name_en)  # name
        for attr, val in attributes:
            obj[attr] = val
        obj["__XCoord__"] = node[ATTRIBUTE_X]
        obj["__YCoord__"] = node[ATTRIBUTE_Y]
        node.Objects.Add(obj)

        obj = RF.GenericInsideObject(
            ROUTE_FRINGE_EXIT,   # geo_type
            obj_name_ex)  # name
        for attr, val in attributes:
            obj[attr] = val
        obj["__XCoord__"] = node[ATTRIBUTE_X]
        obj["__YCoord__"] = node[ATTRIBUTE_Y]
        node.Objects.Add(obj)
