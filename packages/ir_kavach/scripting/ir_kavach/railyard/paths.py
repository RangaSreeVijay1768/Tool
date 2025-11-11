# -*- coding: utf-8 -*-
# Copyright (C) 2022 Prover Technology, all rights reserved

"""
Generate paths

A path is a directed section of a track. It is a low-level type.
"""

# --------------------------------------------------------
# Imports
# --------------------------------------------------------

import prover.specification.types as T
import UtilityAPI
import LCFTableAPI
import LayoutEditorAPI
import RailyardFactory as rf

import re
from PredefinedAttributes import (
    ATTRIBUTE_PROJECT_TREE_PATH,
    ATTRIBUTE_DIRECTION_LEG,
    ATTRIBUTE_BENT_LEG,
    ATTRIBUTE_HIGHLIGHTING_COLOR)
ATTRIBUTE_START_INDEX = "StartIndex"

from iLock_Geography.geo_algorithms import (
    DirObj2DirObjPaths,
    DirObj2EndPaths,
    isPositive,
    outObjIter,
    isSwitch,
    createPath,
    SwitchIter,
    edgeIter,
    ObjectIter
)

from ilock_utils.utils import document_time
from lcf_utils import tables

from .path_name import (
    path_name_si_mrb,
    path_name_si_srb,
    path_name_si_si)
from .path_triple import (
    intersects_at_most_once,
    path_triple_is_minimal,
    covered_by_area_types,
    without_object,
    last_objects_in_path,
)
from .path_helpers import (
    from_facing_to_facing,
    highest_prio_obj,
    create_path)
from .segment_lib import (
    path_length)
from ir_kavach.lcf.geotypes import (
    resolve_union_type,
    RY_TRACK_CIRCUIT_TYPE,
    RY_AREA_TYPES,
    RY_SIGNAL_TYPES,
    RY_MAIN_SIGNAL_TYPES,
    RY_SHUNT_SIGNAL_TYPES,
    RY_CALLING_ON_SIGNAL_TYPES,
    RY_DELIMITER_TYPES,
    RY_DIRECTION_TYPES,
    RY_ROUTE_BUTTON_TYPES,
    RY_DISTANCE_OBJECT_TYPES)

from ir_kavach.common import (
    ATTRIBUTE_DISTANCE,
    ATTRIBUTE_INCREASING,
    ATTRIBUTE_LENGTH,
)

# --------------------------------------------------------
# Constants
# --------------------------------------------------------

# Keep path triple for a path iff:
# 1. the path triple intersect TCs at most once
KEEP_RVAG = lambda ry0, path_triple, path_triples, area_types: (
    intersects_at_most_once(ry0, path_triple, area_types) and
    path_triple_is_minimal(ry0, path_triple, path_triples))

# Keep path triple for a path iff:
# 1. the path triple intersect TCs at most once
# 2. it does not include a g_shunt_route_button object
KEEP_RVAG_NO_SHUNT = lambda ry0, path_triple, path_triples, area_types: (
    KEEP_RVAG(ry0, path_triple, path_triples, area_types) and
    without_object(ry0, path_triple, "g_shunt_route_button"))

# --------------------------------------------------------
# Helpers
# --------------------------------------------------------

unique_names = list()
def get_name_fun(prefix=""):
    def path_name(railyard, path_triple, start_obj, end_obj):
        """ Return name for path. """
        names, rbs = path_name_si_si(railyard, start_obj, end_obj, prefix, unique_names)
        return names[0], rbs
    return path_name

def keep_all(ry0, path_triple, path_triples):
    """ Return True iff path_triple is to be kept for a path. """
    return True

def keep(ry0, path_triple, path_triples):
    """ Return True iff path_triple is to be kept for a path. """
    return KEEP_RVAG_NO_SHUNT(ry0, path_triple, path_triples, RY_AREA_TYPES)

def keep_shunt(ry0, path_triple, path_triples):
    """ Return True iff path_triple is to be kept for a shunt path. """
    return KEEP_RVAG(ry0, path_triple, path_triples, RY_AREA_TYPES)


def path_name_approach(railyard, path_triple, start_obj, end_obj):
    """ Return name for path. """
    names, rbs = path_name_si_si(railyard,
                               start_obj,
                               end_obj,
                               'ap',
                               unique_names)
    return names[0], rbs

def path_name_main(railyard, path_triple, start_obj, end_obj):
    """ Return name for path. """
    names, rbs = path_name_si_mrb(railyard,
                                  path_triple,
                                  start_obj,
                                  end_obj,
                                  'rt',
                                  unique_names)
    return names[0], rbs

def path_name_callon(railyard, path_triple, start_obj, end_obj):
    """ Return name for path. """
    names, rbs = path_name_si_mrb(railyard,
                                  path_triple,
                                  start_obj,
                                  end_obj,
                                  'rt',
                                  unique_names)
    # Use the shortest name for callon routes.
    return names[0], rbs

def path_name_shunt(railyard, path_triple, start_obj, end_obj):
    """ Return name for path. """
    names, rbs = path_name_si_srb(railyard,
                                path_triple,
                                start_obj,
                                end_obj,
                                'shunting_route',
                                unique_names)
    return names[0], rbs


def point_position_string(path):
    po_string = ""
    rev_po = [po for po in
              SwitchIter(path,
                         diverging=True, facing=True)]
    for po in SwitchIter(path,
                         facing=True):
        if po in rev_po:
            po_string += "R"
        else:
            po_string += "N"
    return po_string


def __get_distance(n):
    for o in n.Objects:
        if o.Subtype in RY_DISTANCE_OBJECT_TYPES:
            if o[ATTRIBUTE_DISTANCE] is not None:
                return o[ATTRIBUTE_DISTANCE]
    return None


def _generate_track_circuit_paths(railyard, superpath_types, subpath_type):
    lcf_rows = list()

    folder = ["Design", "Subpaths"]
    for p in list(p for p in railyard.Paths):
        if p.Subtype not in superpath_types:
            continue

        def get_delim(node):
            for o in node.Objects:
                if o.Subtype in RY_DELIMITER_TYPES:
                    return o
            return None

        def get_identifier(node):
            for o in node.Objects:
                if o.Subtype in RY_SIGNAL_TYPES:
                    return o
            # No signal?
            return get_delim(node)

        # Split in two halves, at the delimiter after the last point
        split_node = None
        curr_node = p.End
        if get_delim(curr_node) is not None:
            split_node = curr_node
        for i, edge in enumerate(p.ReverseIterator):
            curr_node = edge.Other(edge.NodeIndex(curr_node)).Node
            if get_delim(curr_node) is not None:
                split_node = curr_node
            if curr_node.Subtype == "SwitchNode":
                break
        if split_node == None or curr_node == p.Start or split_node == p.End:
            # Could not find a node to split in; make a "sub"-path out of the whole route
            edges = list(e for e in p.Iterator)
            subpath = create_path(
                railyard=railyard,
                path_triple=(edges[0].NodeIndex(p.Start), edges, edges[-1].NodeIndex(p.End)),
                name=p.Name + "_sub",
                geo_type=subpath_type,
                folder=folder,
                attributes=[(ATTRIBUTE_HIGHLIGHTING_COLOR, "Purple")])
            lcf_rows.append(LCFTableAPI.CreateRow(
                [LCFTableAPI.AtomicCell(LCFTableAPI.StringValue(p.Name)),
                 LCFTableAPI.AtomicCell(LCFTableAPI.StringValue(subpath.Name))]))
            continue

        edges = list(e for e in p.Iterator)
        start_a = edges[0].NodeIndex(p.Start)
        edges_a = list()
        edges_b = list()
        end_b = edges[-1].NodeIndex(p.End)
        assert end_b
        midpoint_found = False
        for e in p.Iterator:
            if not midpoint_found:
                edges_a.append(e)
            else:
                edges_b.append(e)
            if any(ni.Node == split_node for ni in e.NodeIndices):
                if not midpoint_found:
                    end_a = e.NodeIndex(split_node)
                else:
                    start_b = e.NodeIndex(split_node)
                midpoint_found = True

        #start_name = p.Name.split("-")[0]
        #end_name = p.Name.split("-")[1]
        start_name = p["path_start"]
        end_name = p["path_end"]

        # First half
        name = str(start_name) + "-" + point_position_string(p)
        if not any (pt.Name == name for pt in railyard.Paths):
            subpath = create_path(
                railyard=railyard,
                path_triple=(start_a, edges_a, end_a),
                name=name,
                geo_type=subpath_type,
                folder=folder,
                attributes=[(ATTRIBUTE_HIGHLIGHTING_COLOR, "Purple")])
        lcf_rows.append(LCFTableAPI.CreateRow(
            [LCFTableAPI.AtomicCell(LCFTableAPI.StringValue(p.Name)),
             LCFTableAPI.AtomicCell(LCFTableAPI.StringValue(name))]))

        # Second half
        name = get_identifier(start_b.Node).Name + "-" + str(end_name) + "_s"
        if not any (pt.Name == name for pt in railyard.Paths):
            subpath = create_path(
                railyard=railyard,
                path_triple=(start_b, edges_b, end_b),
                name=name,
                geo_type=subpath_type,
                folder=folder,
                attributes=[(ATTRIBUTE_HIGHLIGHTING_COLOR, "Purple")])
        lcf_rows.append(LCFTableAPI.CreateRow(
            [LCFTableAPI.AtomicCell(LCFTableAPI.StringValue(p.Name)),
             LCFTableAPI.AtomicCell(LCFTableAPI.StringValue(name))]))

    table = LCFTableAPI.CreateTable("t_component_paths", lcf_rows,
                                    "Component paths")
    LayoutEditorAPI.CurrentRailyard = railyard
    LCFTableAPI.AddCheckedRequiredTable(table)


def create_line_number_table(railyard, table_storage):
    lcf_rows = []
    for line in railyard.Paths:
        if line.Subtype == "g_line":
            if (not is_siding_line(line) and
                not any(obj for obj in ObjectIter(line) if obj.Subtype == "g_line_number")):
                UtilityAPI.LogError(f"Line {line.Name} has no line number.")
                continue
            for edge in line.Iterator:
                n0 = edge.NodeIndices[0].Node
                n1 = edge.NodeIndices[1].Node
                for n in (n0, n1):
                    for o in n.Objects:
                        if o.Subtype == "g_line_number":
                            try:
                                match = re.search(r'\d+$', o.Name)
                                ln = int(match.group(0))
                                lcf_rows.append([line.Name, ln])
                            except:
                                UtilityAPI.LogError(f"Could not parse line number on object {o.Name}")

    table_storage.append(tables.make_lcf_table("t_line_number", lcf_rows, ''))


# Interface
# --------------------------------------------------------


def is_siding_line(path):
    """Return True if path is a siding line."""
    if path.Subtype != "g_line":
        return False
    name_upper = path.Name.upper()
    return (("SIDING" in name_upper or "SD" in name_upper)
            and not ("MAIN" in name_upper or "LOOP" in name_upper))


def add_end_objects(railyard):
    """
    For each end node, add an end object.
    """
    for node in railyard.Graph.Nodes:
        if node.Degree == 1 and not any(o for o in node.Objects
                                        if o.Subtype in RY_DISTANCE_OBJECT_TYPES):
            end_obj = rf.GenericInsideObject(
                "g_end_object",
                "end_object_%s_%s" % (node.X, node.Y))
            end_obj[ATTRIBUTE_PROJECT_TREE_PATH] = '/'.join(
                ['Design', 'End objects'])
            node.Objects.Add(end_obj)


def generate(railyard, table_storage):

    add_end_objects(railyard)
    # Compute line number
    create_line_number_table(railyard, table_storage)

    # Approach
    path_type = "g_ap_sig2sig"
    document_time(
        lambda: create_paths(
            railyard,
            # Path generator
            DirObj2DirObjPaths(railyard,
                               # From
                               gType=RY_MAIN_SIGNAL_TYPES,
                               # To
                               gTypeEnd=RY_MAIN_SIGNAL_TYPES,
                               beginFacing=False,
                               endFacing=None),
            # Subdir
            "Approaches",
            # Geo type name
            path_type,
            name_callback=path_name_approach,
            path_triple_ok_callback=keep_all),
        "Time [Path generation (%s)]" % path_type,
        issue_log_note=False)

    # Approach shunt
    path_type = "g_aps_sig2sig"
    document_time(
        lambda: create_paths(
            railyard,
            # Path generator
            DirObj2DirObjPaths(railyard,
                               # From
                               gType=RY_SHUNT_SIGNAL_TYPES,
                               # To
                               gTypeEnd=RY_SIGNAL_TYPES,
                               beginFacing=False,
                               endFacing=None),
            # Subdir
            "Approaches",
            # Geo type name
            path_type,
            name_callback=path_name_approach,
            path_triple_ok_callback=keep_all),
        "Time [Path generation (%s)]" % path_type,
        issue_log_note=False)

    # Main routes
    path_type = "g_sig2sig"
    document_time(
        lambda: create_paths(
            railyard,
            # Path generator
            DirObj2DirObjPaths(railyard,
                               # From
                               gType=RY_MAIN_SIGNAL_TYPES,
                               # To
                               gTypeEnd=RY_MAIN_SIGNAL_TYPES +
                               ["g_fringe_exit", "g_overlap_end"],
                               beginFacing=True,
                               endFacing=True),
            # Subdir
            "Routes",
            # Geo type name
            path_type,
            name_callback=path_name_main,
            path_triple_ok_callback=keep),
        "Time [Path generation (%s)]" % path_type,
        issue_log_note=False)

    # Calling on
    path_type = "g_co_sig2sig"
    document_time(
        lambda: create_paths(
            railyard,
            # Path generator
            DirObj2DirObjPaths(railyard,
                               # From
                               gType=RY_CALLING_ON_SIGNAL_TYPES,
                               # To
                               gTypeEnd=RY_MAIN_SIGNAL_TYPES +
                               ["g_fringe_exit",],
                               beginFacing=True,
                               endFacing=True),
            # Subdir
            "Routes",
            # Geo type name
            path_type,
            name_callback=path_name_callon,
            path_triple_ok_callback=keep),
        "Time [Path generation (%s)]" % path_type,
        issue_log_note=False)

    # Shunting route
    path_type = "g_sh_sig2sig"
    document_time(
        lambda: create_paths(
            railyard,
            # Path generator
            DirObj2DirObjPaths(railyard,
                               # From
                               gType=RY_SHUNT_SIGNAL_TYPES,
                               # To
                               gTypeEnd=RY_ROUTE_BUTTON_TYPES,
                               beginFacing=True,
                               endFacing=None),
            # Subdir
            "Routes",
            # Geo type name
            path_type,
            name_callback=path_name_shunt,
            path_triple_ok_callback=keep_shunt),
        "Time [Path generation (%s)]" % path_type,
        issue_log_note=False)

    # Distant path
    path_type = "g_d_sig2sig"
    document_time(
        lambda: create_paths(
            railyard,
            # Path generator
            DirObj2DirObjPaths(railyard,
                               # From
                               gType=["g_sig_ygy", "g_sig_ygyr"],
                               # To
                               gTypeEnd=["g_sig_gyr"],
                               beginFacing=True,
                               endFacing=True),
            # Subdir
            "Routes",
            # Geo type name
            path_type,
            name_callback=path_name_main,
            path_triple_ok_callback=keep),
        "Time [Path generation (%s)]" % path_type,
        issue_log_note=False)

    # Distance path
    path_type = "g_distance_path"
    paths = document_time(
        lambda: create_paths(
            railyard,
            # Path generator
            DirObj2DirObjPaths(railyard,
                               # From
                               gType=RY_DISTANCE_OBJECT_TYPES,
                               # To
                               gTypeEnd=RY_DISTANCE_OBJECT_TYPES,
                               beginFacing=None,
                               endFacing=None),
            # Subdir
            "Distance paths",
            # Geo type name
            path_type,
            name_callback=get_name_fun("distance_"),
            path_triple_ok_callback=keep_all,
            add_to_railyard=False),
        "Time [Path generation (%s)]" % path_type,
        issue_log_note=False)
    end_node_path = []
    for p in paths:
        ds = __get_distance(p.Start)
        de = __get_distance(p.End)
        if ds is None or de is None:
            if (any(o for o in p.Start.Objects if o.Subtype == "g_end_object") and
                any(o for o in p.End.Objects if o.Subtype in RY_MAIN_SIGNAL_TYPES)):
                end_node_path.append(p)
            else:
                UtilityAPI.LogWarning(
                    f"Could not find the length of distance path {p.Name}.")
        else:
            p[ATTRIBUTE_LENGTH] = str(abs(int(de) - int(ds)))
            if int(de) >= int(ds):
                p[ATTRIBUTE_INCREASING] = "True"
            else:
                p[ATTRIBUTE_INCREASING] = "False"
        railyard.Paths.Add(p)

    # Compute the length of distance paths with end objects.
    # The length is calculated based on the ratio of pixel length to the length
    # of other paths. It is used to add N tags for signals.
    for path in end_node_path:
        path[ATTRIBUTE_LENGTH] = '21000'
        for d_path in paths:
            if d_path.Start == path.End:
                len_ratio = path_length(path) / path_length(d_path)
                if d_path[ATTRIBUTE_LENGTH] is not None:
                    l = int(round(float(d_path[ATTRIBUTE_LENGTH]) * len_ratio))
                    if l > 20000:
                        path[ATTRIBUTE_LENGTH] = str(l)
                        path[ATTRIBUTE_INCREASING] = d_path[ATTRIBUTE_INCREASING]
                    break

    _generate_track_circuit_paths(railyard, ["g_sig2sig", "g_sh_sig2sig"],
                                  "g_rt_path_set_path")

    LayoutEditorAPI.CurrentRailyard = railyard


def create_paths(railyard,
                 path_generator,
                 subdir,
                 geo_type,
                 name_callback,
                 path_triple_ok_callback=None,
                 reverse_paths=False,
                 color=None,
                 add_to_railyard=True):
    """
    Create paths using the given path_generator.

    If add_to_railyard is set to False, the paths are not added to the
    railyard at the end. This lets the user tweak the paths before
    they are added (and become immutable).
    """
    result = list()
    path_triples = list(path_generator.generate())
    for path_triple in path_triples:
        if ((path_triple_ok_callback is not None and
             not path_triple_ok_callback(railyard, path_triple, path_triples))):
            continue
        start_ni, edges, end_ni = path_triple

        # Loop over start objects
        for start_obj in path_generator.startObjects(start_ni):
            # Get first matching end object
            end_obj = next(path_generator.endObjects(end_ni))

            if reverse_paths:
                start_obj, end_obj = end_obj, start_obj
                path_triple = end_ni, tuple(reversed(edges)), start_ni
                start_ni, edges, end_ni = path_triple

            # Get appropriate name
            path_name, route_buttons = name_callback(
                railyard, path_triple, start_obj, end_obj)

            # Get folder (subpath of start_obj)
            try:
                folder = '/'.join([start_obj[ATTRIBUTE_PROJECT_TREE_PATH],
                                   start_obj.Name,
                                   subdir])
            except:
                try:
                    folder = '/'.join([end_obj[ATTRIBUTE_PROJECT_TREE_PATH],
                                       end_obj.Name,
                                       subdir])
                except:
                    folder = '/'.join(['Design', 'Unknown'])

            # Greate geo path
            path = createPath(
                subtype=geo_type,
                name=path_name,
                start_node=start_ni.Node,
                edges=edges,
                start_obj=start_obj,
                end_obj=end_obj)
            if color:
                path[ATTRIBUTE_HIGHLIGHTING_COLOR] = color
            path[ATTRIBUTE_PROJECT_TREE_PATH] = folder
            path_dir = "1" if start_ni != edges[0].Positive else "0"
            path[ATTRIBUTE_DIRECTION_LEG] = path_dir
            path[ATTRIBUTE_START_INDEX] = str(start_ni.Index)
            for rb in route_buttons:
                path["route_button"] = rb
            result.append(path)
            if add_to_railyard:
                railyard.Paths.Add(path)
    return result
