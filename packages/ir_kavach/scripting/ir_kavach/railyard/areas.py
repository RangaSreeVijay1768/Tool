# -*- coding: utf-8 -*-
# Copyright (C) 2022 Prover Technology, all rights reserved

"""
Generate areas.

An area is a set of edges.
"""

# --------------------------------------------------------
# Imports
# --------------------------------------------------------

from collections import OrderedDict

import prover.specification.types as T

import UtilityAPI
import LCFTableAPI
import LayoutEditorAPI

import RailyardFactory as RF

from PredefinedAttributes import (
    ATTRIBUTE_PROJECT_TREE_PATH,
    ATTRIBUTE_DIRECTION_LEG,
    ATTRIBUTE_BENT_LEG,
    ATTRIBUTE_HIGHLIGHTING_COLOR,
    ATTRIBUTE_X)

ATTRIBUTE_START_INDEX = "StartIndex"

from iLock_Geography.geo_algorithms import (
    DirObj2DirObjPaths,
    DirObj2EndPaths,
    generateArea,
    createArea,
    edgeIter,)

from ir_kavach.lcf.geotypes import (
    resolve_union_type,
    RY_BERTHING_LINE_SECTION_DELIMITER_TYPES,
    RY_TRACK_CIRCUIT_TYPE,
    RY_AREA_TYPES,
    RY_SIGNAL_TYPES,
    RY_POINT_TYPES,
    RY_MAIN_SIGNAL_TYPES,
    RY_SHUNT_SIGNAL_TYPES,
    RY_CALLING_ON_SIGNAL_TYPES,
    RY_DELIMITER_TYPES,
    RY_DIRECTION_TYPES,
    RY_ROUTE_BUTTON_TYPES,
    RY_DEAD_END,
    RY_SAND_HUMP,
    RY_DISTANCE_OBJECT_TYPES)

from .path_triple import (objects_in_path_ordered)
from .signals import generate as sig_type_generate
from .paths import is_siding_line


def inward_border_iterator(area):
    """ Yields all border node indices of the area that point inward. """
    borderNodes = OrderedDict((border_ni.Node, None)
                              for border_ni in area.BorderIterator)
    for node in borderNodes:
        for i in range(node.Degree):
            ni = RF.NodeIndex(node, i)
            if area.Edges[ni]:
               yield ni


def gen_berthing_line_sections(railyard, table_storage):
    vdu_panel = [obj for obj in railyard.AuxiliaryObjects
                 if obj.Subtype == 'g_vdu_panel'][0]
    center_x = int(vdu_panel[ATTRIBUTE_X])

    for line in railyard.Paths:
        if line.Subtype != "g_line":
            continue

        seed_nodes = set()

        for edge in edgeIter(line):
            n1 = edge[0].Node
            n2 = edge[1].Node
            if (n1.X - center_x) * (n2.X - center_x) <= 0:
                seed_nodes.add(n1)
                seed_nodes.add(n2)

        if not seed_nodes:
            continue

        name = "Berthing sections " + line.Name
        area = generateArea("g_berthing_line_section",
                            name,
                            railyard.Graph,
                            delimUserTypes=(
                                RY_BERTHING_LINE_SECTION_DELIMITER_TYPES +
                                RY_POINT_TYPES # Don't go past points
                            ),
                            nodes=seed_nodes)

        # If the area contains points, we need to subtract,
        # for each point, the area to the nearest delimiter.
        # See https://github.com/BHEPL/ir_kavach/issues/57.
        path_triples_to_subtract = list(
            DirObj2DirObjPaths(
                railyard,
                noSuffix=True,
                gType=RY_POINT_TYPES,
                beginFacing=None,
                gTypeEnd=RY_DELIMITER_TYPES,
                endFacing=None,
                restriction=area
            ).generate()
        )
        edges_to_subtract = set().union(
            *(set(edges) for _, edges, _ in path_triples_to_subtract)
        )
        area = createArea(
            "g_berthing_line_section",
            name,
            nodes=[],
            edges=set(area.Edges) - edges_to_subtract,
        )
        area[ATTRIBUTE_PROJECT_TREE_PATH] = "Design/Berthing Sections"
        area[ATTRIBUTE_HIGHLIGHTING_COLOR] = "Black"
        railyard.Areas.Add(area)


def isDelimiting(obj, node_index):
    if obj.Subtype in RY_POINT_TYPES:
        return True
    if obj["is_home"] == "True" or obj["is_advanced_starter"] == "True":
        return True
    return False

# --------------------------------------------------------
# Interface
# --------------------------------------------------------

def generate(railyard, table_storage):
    # Block sections
    bs_edges = set()
    for line in railyard.Paths:
        i = 1
        if ((not line.Subtype == "g_line" or
             is_siding_line(line) or
             "LOOP" in line.Name.upper())):
            continue
        for node in [line.Start, line.End]:
            seed_nodes = [node]
            bs = generateArea("g_block_section",
                              "Block section " + line.Name + " " + str(i),
                              railyard.Graph,
                              delimUserTypes=RY_SIGNAL_TYPES + RY_POINT_TYPES,
                              nodes=seed_nodes,
                              isDelimiting=isDelimiting)
            i += 1
            bs[ATTRIBUTE_PROJECT_TREE_PATH] = "Design/Block sections"
            railyard.Areas.Add(bs)
            for edge in bs.Edges:
                bs_edges.add(edge)

    # Station section
    ss = createArea("g_station_section", "station_section",
                    list(), (e for e in railyard.Graph.Edges if not e in bs_edges))
    i += 1
    ss[ATTRIBUTE_PROJECT_TREE_PATH] = "Design/Station section"
    railyard.Areas.Add(ss)

    for edge in [e for e in railyard.Graph.Edges if not e in bs_edges]:
        for node_index in edge.NodeIndices:
            for o in node_index.Node.Objects:
                if o.Subtype in RY_SIGNAL_TYPES and not o.Name[0].isalpha():
                    o.Name = "S" + o.Name

    # Locations
    for n in railyard.Graph.Nodes:
        for obj_loc in (o
                        for o in n.Objects
                        if o.Subtype == "g_obj_location"):
            vertically_neighbouring_edges = [
                e
                for e in railyard.Graph.Edges
                if ((e.NodeIndices[0].Node.X <= n.X <= e.NodeIndices[1].Node.X) or
                    (e.NodeIndices[1].Node.X <= n.X <= e.NodeIndices[0].Node.X))]
            loc = generateArea("g_location", obj_loc.Name + "_area",
                               railyard.Graph,
                               delimUserTypes=["g_station_boundary"],
                               nodes=[n],
                               edges=vertically_neighbouring_edges)
            loc[ATTRIBUTE_PROJECT_TREE_PATH] = obj_loc[ATTRIBUTE_PROJECT_TREE_PATH]
            railyard.Areas.Add(loc)

    # Berthing line sections
    gen_berthing_line_sections(railyard, table_storage)
