#
# Copyright (C) 2014 Prover Technology, All Rights Reserved
#

"""
Creates tags
"""

import sys
from collections import defaultdict, deque
import string
import math
import os
from weakref import ref
import xlrd
from ..lcf.geotypes import (
    RY_TAG_TYPES,
    RY_TIN_DELIMITER_TYPES,
    RY_TIN_TYPES,
    RY_POINT_TYPES,
    RY_SIGNAL_TYPES,
    RY_MAIN_SIGNAL_TYPES,
    RY_CROSSOVER_TYPE,
    RY_DEAD_END,
    RY_SAND_HUMP,
    RY_BSLB
)
from ..common import ATTRIBUTE_DISTANCE, ATTRIBUTE_SOURCE_SIGNAL

from PredefinedAttributes import (
    ATTRIBUTE_PROJECT_TREE_PATH,
    ATTRIBUTE_HIGHLIGHTING_COLOR,
    ATTRIBUTE_DIRECTION_LEG,
    ATTRIBUTE_BENT_LEG,
    ATTRIBUTE_INTERACTIVE_OBJECT,
    ATTRIBUTE_LABEL_X,
    ATTRIBUTE_LABEL_Y,
    ATTRIBUTE_ROTATION,
    ATTRIBUTE_X,
    ATTRIBUTE_Y,
)
import ProjectAPI

from iLock_Geography.geo_algorithms import (
    DirObj2DirObjPaths,
    DirObj2EndPaths,
    generateArea,
    createArea,
    DirObjectIter,
    ObjectIter,
    nodeIter,
    edgeIter,
    isPositive)
import UtilityAPI
import RailyardFactory as RF

from iLock_Geography.geo_algorithms import (
    SwitchIter,
)

from ..lcf.geotypes import (
    RY_BERTHING_LINE_SECTION_DELIMITER_TYPES,
    RY_TAG_TYPES,
    RY_TAG_1000M,
    RY_TIN_DELIMITER_TYPES,
    RY_TIN_TYPES,
    RY_POINT_TYPES,
    RY_SIGNAL_TYPES,
    RY_MAIN_SIGNAL_TYPES,
    RY_CROSSOVER_TYPE,
    RY_DEAD_END,
    RY_SAND_HUMP,
    RY_LEVEL_CROSSING_TRACK
)
from ..common import (
    ATTRIBUTE_DISTANCE,
    ATTRIBUTE_SOURCE_SIGNAL,
    ATTRIBUTE_LENGTH,
    ATTRIBUTE_INCREASING,
)
from ir_kavach import common
from ir_kavach.railyard import segment_lib
from .areas import inward_border_iterator
from .paths import is_siding_line
from .path_triple import without_object
ATTRIBUTE_ORIGIN = "Origin"


INPUT_DIR = os.path.join(ProjectAPI.Location, "inputs")

OBSTACLE_OBJECT_TYPES = RY_SIGNAL_TYPES + RY_POINT_TYPES + [
    RY_CROSSOVER_TYPE +
    RY_DEAD_END +
    RY_SAND_HUMP +
    RY_BSLB 
    ]

# ------------------------------------------
# Utility functions
# ------------------------------------------

def get_main_line_for_object(element, railyard):
    """Get the main line path for a given object/or node ."""
    for path in railyard.Paths:
        if (path.Subtype == "g_line" and "LOOP" not in path.Name.upper()
            and not is_siding_line(path)):
            if element in ObjectIter(path) or element in list(path.Iterator):
                return path
    return None

def suitable_label_position(edges):
    if not edges:
        return 0, 0

    # Compute bounding box of all nodes
    all_nodes = [ni.Node for e in edges for ni in e.NodeIndices]
    min_x = min(n.X for n in all_nodes)
    max_x = max(n.X for n in all_nodes)
    min_y = min(n.Y for n in all_nodes)
    max_y = max(n.Y for n in all_nodes)
    center_x = (min_x + max_x) / 2
    center_y = (min_y + max_y) / 2

    best_score = float('inf')
    best_pos = (0, 0)

    for edge in edges:
        n1 = edge.NodeIndices[0].Node
        n2 = edge.NodeIndices[1].Node

        # Midpoint of edge
        mid_x = (n1.X + n2.X) / 2
        mid_y = (n1.Y + n2.Y) / 2

        # Distance of midpoint to center of bounding box
        dist_center = ((mid_x - center_x)**2 + (mid_y - center_y)**2)**0.5

        # Vertical delta (prefer small delta => more horizontal)
        dy = abs(n1.Y - n2.Y)
        dx = abs(n1.X - n2.X)
        if dx == 0:
            slope_penalty = 1000  # vertical edge -> very bad
        else:
            slope_penalty = dy / dx  # smaller is better

        # Total score: weight between center distance and slope
        score = dist_center + 50 * slope_penalty

        if score < best_score:
            best_score = score
            best_pos = int(mid_x) - 5, int(mid_y) - 40

    return best_pos


def get_range(s):
    if s is None:
        UtilityAPI.LogError("No range given. TAG and TIN ranges must be set "
                            "on the 'location' object.")
        return 1, sys.maxsize
    parts = s.strip().split('-')
    if len(parts) != 2:
        raise ValueError(f"Invalid range format: '{s}' (expected 'x-y')")
    try:
        x = int(parts[0].strip())
        y = int(parts[1].strip())
    except ValueError:
        raise ValueError(f"Could not convert parts to integers: '{s}'")
    return x, y


def get_segment_length(seg):
    length_string = seg[ATTRIBUTE_LENGTH]
    if length_string is None:
        return None
    length = int(length_string)
    return length


def get_crossover_distance(co):
    crossover_switches = []
    for node in co.Nodes:
        for obj in node.Objects:
            if obj.Subtype in RY_POINT_TYPES:
                crossover_switches.append(obj)
    if len(crossover_switches) != 2:
        UtilityAPI.LogWarning("Could not locate the switches that make up "
                              "crossover %s, will not set distance for "
                              "corresponding tag." % co.Name)
        return -1
    tag_distance = 0
    for sw in crossover_switches:
        switch_distance = int(sw[ATTRIBUTE_DISTANCE])
        if switch_distance is None or switch_distance <= 0:
            UtilityAPI.LogWarning("Switch has an invalid %s distance"
                                  "attribute.")
            return -1
        tag_distance = tag_distance + switch_distance/2
    return int(tag_distance)


def get_border_tag_positions():
    """
    Read Border Tag positions from file Station Info.xlsx
    Expected column names: BDT_POS_UP_MAIN1, BDT_POS_UP_MAIN2,
    BDT_POS_DN_MAIN1, BDT_POS_DN_MAIN2, etc.
    Returns a dictionary {column_name: position_value} for the matched station.
    """
    station_name = ProjectAPI.Name.strip().lower().replace("station", "")
    excel_path = INPUT_DIR + "/Station Info.xlsx"

    try:
        book = xlrd.open_workbook(excel_path)
        try:
            sheet = book.sheet_by_name("Station Info Config")
        except xlrd.biffh.XLRDError:
            UtilityAPI.LogWarning("Could not find sheet 'Station Info Config' in %s." % excel_path)
            return {}

        # Locate header row and indices of relevant columns
        header_row = None
        name_col_idx = None
        bdt_col_indices = {}

        for hdr in range(min(4, sheet.nrows)):
            tmp_name = None
            tmp_bdt_cols = {}
            for col_idx in range(sheet.ncols):
                val = str(sheet.cell_value(hdr, col_idx)).strip().upper()
                if val == "STATION NAME":
                    tmp_name = col_idx
                elif val.startswith("BDT_POS"):
                    tmp_bdt_cols[val] = col_idx
            if tmp_bdt_cols:
                header_row = hdr
                name_col_idx = tmp_name if tmp_name is not None else 0
                bdt_col_indices = tmp_bdt_cols
                break

        if not bdt_col_indices:
            UtilityAPI.LogWarning("Could not find any BDT_POS columns in %s." % excel_path)
            return {}

        target = station_name.strip().lower()

        for row_idx in range(header_row + 1, sheet.nrows):
            name_cell = str(sheet.cell_value(row_idx, name_col_idx)).strip().lower()
            if name_cell == target and name_cell != "":
                result = {}
                for col_name, col_idx in bdt_col_indices.items():
                    val = sheet.cell_value(row_idx, col_idx)
                    try:
                        # Convert to float first, round, then to int to handle values like '96284623.0'
                        pos_val = int(round(float(val)))
                        result[col_name] = pos_val
                    except (TypeError, ValueError):
                        UtilityAPI.LogWarning("Invalid value for %s in row %d: %s" % (col_name, row_idx + 1, val))
                        continue
                return result

        UtilityAPI.LogWarning("Station '%s' not found in %s." % (station_name, excel_path))
        return {}

    except Exception as e:
        UtilityAPI.LogWarning(f"Could not read Border Tag positions from {excel_path}: {e}")
        return {}

class SegmentExplorer():
    def __init__(self, railyard):
        # Edge splitting data
        self.en_to_segs = segment_lib.get_end_node_to_segments_dict(railyard)
        self.sn_to_segs = segment_lib.get_start_node_to_segments_dict(railyard)

    # Helpers for finding positions along segments
    def get_next_segments(self, node, direction_index, diverging=None):
        """
        Find the segment that starts in 'node' such that after traversing
        the segment through the node you will exit through the leg
        'direction_index'.
        """
        # Find the opposite indices
        seg_candidates = self.sn_to_segs[node]
        done = list()
        for seg in seg_candidates:
            if diverging is None:
                pass
            else:
                # There should be no points in the opposite alignment
                if any((True for po in SwitchIter(seg, not diverging))):
                    continue
            if any(segment_lib.equal_paths(seg, d) for d in done):
                continue
            for first_edge in seg.Iterator:
                break
            ni = first_edge.NodeIndex(node)
            if ni.Index == direction_index:
                yield seg
                done.append(seg)
    def get_previous_segments(self, node, direction_index, diverging=None):
        """
        Find the segment that ends in 'node', such that after traversing
        the segment through the node you will exit through the leg
        'direction_index'.
        """
        # Find the opposite indices
        indices = [i for i in node.Outgoing(direction_index)]
        seg_candidates = self.en_to_segs[node]
        done = list()
        for seg in seg_candidates:
            if diverging is None:
                pass
            else:
                # There should be no points in the opposite alignment
                if any((True for po in SwitchIter(seg, not diverging))):
                    continue
            if any(segment_lib.equal_paths(seg, d) for d in done):
                continue
            for last_edge in seg.ReverseIterator:
                break
            ni = last_edge.NodeIndex(node)
            if ni.Index in indices:
                yield seg
                done.append(seg)
    def get_positions(self, node, direction_index, distance,
                      forwards=False, diverging=None):
        """
        Recursively yields all possible (edge, position) tuples located
        `distance` meters backwards/forwards along segments starting from `node` and
        `direction_index`.

        `diverging` decides which switch positions are allowed along the paths
        """
        if forwards:
            segs = self.get_next_segments(node, direction_index, diverging)
        else:
            segs = self.get_previous_segments(node, direction_index, diverging)
        for seg in segs:
            cm_length = get_segment_length(seg)
            if cm_length is None:
                continue  # Skip this segment if length is unknown

            length = cm_length / 100  # Convert cm to meters

            if length >= distance:
                # The target lies within this segment
                if forwards:
                    prop = distance / length
                else:
                    prop = 1 - distance / length
                offset = segment_lib.path_length(seg) * prop
                yield (
                    segment_lib.get_edge_at_offset(seg, offset),
                    segment_lib.get_position_at_offset(seg, offset),
                    seg[ATTRIBUTE_INCREASING] == "True"
                )
            else:
                # Recurse further
                remaining_distance = distance - length
                if forwards:
                    for last_edge in seg.ReverseIterator:
                        break  # Get last edge
                    node = seg.End
                    for index in node.Outgoing(last_edge.NodeIndex(node).Index):
                        # Recurse and yield any matches from deeper segments
                        yield from self.get_positions(
                            node, index, remaining_distance, forwards, diverging)

                else:
                    for first_edge in seg.Iterator:
                        break  # Get first edge
                    node = seg.Start
                    index = first_edge.NodeIndex(node).Index
                    # Recurse and yield any matches from deeper segments
                    yield from self.get_positions(
                        node, index, remaining_distance, forwards, diverging)


def get_bop_node(signal, signal_node, line):
    """
    Get the Block Overlap Point node for a given signal on a specific line:
    If the signal is located at a TC limit node, then return the next TC
    limit node. Otherwise, return the TC limit node right after the next
    TC limit node.
    """
    list_egdes = list(line.Iterator)
    list_nodes = []
    for edge in list_egdes:
        for ni in edge.NodeIndices:
            if ni.Node not in list_nodes:
                list_nodes.append(ni.Node)

    if signal in list(DirObjectIter(line, facing=False)):
        list_nodes.reverse()

    idx = list_nodes.index(signal_node)
    tc_limits_after = [
        n for n in list_nodes[idx + 1:]
        if any(o.Subtype == "g_delim_track_circuit" for o in n.Objects)]

    # Determine if signal is at a TC limit node
    if any(o.Subtype == "g_delim_track_circuit" for o in signal_node.Objects):
        return tc_limits_after[0]
    else:
        return tc_limits_after[1] if len(tc_limits_after) > 1 else None


def get_adv_signal(path, sig):
    """Get the advanced starter signal on a line, if any."""
    for o in ObjectIter(path):
        if (o.Subtype in RY_SIGNAL_TYPES and
            o["is_advanced_starter"] == "True"):
            return o

    last_switch = None
    if sig in DirObjectIter(path, facing=True):
        switches = list(DirObjectIter(path, facing=False))
        if len(switches) > 0:
            last_switch = switches[-1]
    else:
        switches = list(DirObjectIter(path, facing=True))
        if len(switches) > 0:
            last_switch = switches[0]

    if last_switch:
        return last_switch

    UtilityAPI.LogError(f"No advanced starter or converging switch found for path: {path.Name}")
    return None

def is_position_safe(path, target_pos_cm, safe_margin_cm=5000):
    """
    Checks if a target position (in cm) is safe by ensuring it is at least
    50 m away from all other obstacle objects/tags on the path.
    """
    # Check "obstacles"
    for obj in ObjectIter(path):
        if obj.Subtype in OBSTACLE_OBJECT_TYPES:
            try:
                obj_dist_cm = int(obj[common.ATTRIBUTE_DISTANCE])
                if abs(target_pos_cm - obj_dist_cm) < safe_margin_cm:
                    # Position is too close to an obstacle
                    return False
            except (ValueError, TypeError):
                continue
    # Check "tags"
    all_tag_distances = [int(t[common.ATTRIBUTE_DISTANCE])
                        for t in ObjectIter(path, types=RY_TAG_TYPES)]
    for tag_dist_cm in all_tag_distances:
        if abs(target_pos_cm - tag_dist_cm) < safe_margin_cm:
            return False
    return True

def get_tag_type(border_sig):
    """Determine the tag type based on the border signal's direction leg."""
    if border_sig[ATTRIBUTE_DIRECTION_LEG] == '1':
        return "g_tag_adjacent_line_right" 
    return "g_tag_adjacent_line_left"


def get_opposing_home_signal(signal, path):
    """Get the opposing home signal on the line, if any."""
    for o in ObjectIter(path):
        if (o["is_home"] == "True" and o[ATTRIBUTE_DIRECTION_LEG] != signal[ATTRIBUTE_DIRECTION_LEG]):
            return o

    return None

def is_bidirectional_line(path):
    """Check if the line has valid signals in both directions."""
    has_forward_signal = any(sig.Subtype in RY_MAIN_SIGNAL_TYPES for sig in DirObjectIter(path, facing=True))
    has_reverse_signal = any(sig.Subtype in RY_MAIN_SIGNAL_TYPES for sig in DirObjectIter(path, facing=False))
    if has_forward_signal and has_reverse_signal:
        return True
    return False

def is_line_increasing(path):
    """Check if the line is increasing in distance from start to end."""
    objects = list(ObjectIter(path))
    sigs = [obj for obj in objects if obj.Subtype in RY_SIGNAL_TYPES]
    for i in range(len(sigs) - 1):
        dist1 = int(sigs[i][common.ATTRIBUTE_DISTANCE])
        dist2 = int(sigs[i + 1][common.ATTRIBUTE_DISTANCE])
        if dist2 > dist1:
            return True
    return False


class TagCreator():
    def __init__(self, railyard):
        self.i, self.i_max = get_range(common.get_location()["tag_id_range"])
        self.distance_names = {}
        self.railyard = railyard

    def create_tag(self, n, tag_type, distance=-1, direction=None, 
                   signal=None, diff_val=None, diff_sign=None):
        # Create tag
        name = f"R-{self.i}"
        if direction is not None:
            t = RF.SignalObject(tag_type, name)
            t[ATTRIBUTE_DIRECTION_LEG] = direction
            if tag_type == "g_tag_adjacent_line_right" or tag_type == "g_tag_adjacent_line_left":
                t[ATTRIBUTE_DIRECTION_LEG] = '1'
        else:
            t = RF.GenericInsideObject(tag_type, name)
        t[ATTRIBUTE_PROJECT_TREE_PATH] = "Design/Tags"
        # Try to center the label over/under the object
        if direction is None or int(direction) > 0:
            t[ATTRIBUTE_LABEL_X] = str(int(n.X) - 10)
        else:
            t[ATTRIBUTE_LABEL_X] = str(int(n.X) - 25)
        # Place label below tag, as per issue #47
        t[ATTRIBUTE_LABEL_Y] = str(int(n.Y) + 10)
        if signal is not None:
            t[ATTRIBUTE_SOURCE_SIGNAL] = signal.Name
        t[ATTRIBUTE_DISTANCE] = str(distance)
        t["ID"] = str(self.i)
        self.i += 1
        n.Objects.Add(t)
        self.add_distance_label(t, n, diff_val, diff_sign)
        return t

    def create_tag_at_distance(
            self, se,
            directed_obj, signal_node, tag_type, distance_meters, 
            forwards=True, diff_val=None, diff_sign=None):

        for edge, pos, increasing in se.get_positions(
                signal_node, int(directed_obj[ATTRIBUTE_DIRECTION_LEG]),
                distance_meters,
                forwards=forwards, diverging=False):
            if pos is None:
                UtilityAPI.LogWarning(
                    f"No {tag_type} tag could be added for {directed_obj.Name}.")
                continue
            x = pos[0]
            y = pos[1]
            offset = 100 * distance_meters * (1 if forwards == increasing else -1)

            # Create new node
            node_name = f"{tag_type.replace('g_tag_', '').upper()}-tag node X={x} Y={y}"
            new_node = RF.PassageNode(node_name)
            new_node[ATTRIBUTE_X] = str(x)
            new_node[ATTRIBUTE_Y] = str(y)

            # Add tag to the new node
            if tag_type == "g_tag_adjustment":
                dir = None
            else:
                dir = directed_obj[ATTRIBUTE_DIRECTION_LEG]
            tag = self.create_tag(
                new_node, tag_type,
                distance=int(directed_obj[ATTRIBUTE_DISTANCE]) + offset,
                direction=dir, diff_val=diff_val, diff_sign=diff_sign)
            return True, (tag, edge, new_node)
        return False, (None, None, None)

    space = 1
    def add_distance_label(self, tag, n, diff_val=None, diff_sign=None):
        # Create distance label for tag. It is placed below the tag,
        # as per issue #47.
        distance = int(tag[ATTRIBUTE_DISTANCE])
        if distance > 0:
            distance = f"{round(distance / 100):,}".replace(",", ".")
            if distance in self.distance_names:
                self.distance_names[distance] += 1
                distance = "%s%s" % (
                    distance,
                    " " * self.distance_names[distance])
            else:
                self.distance_names[distance] = 0
            if diff_val is not None:
                distance = f"Abs1: {distance}"
                distance = distance + " " * self.space
                self.space += 1
                
            d = RF.GenericInsideObject("g_distance_label", distance)
            d[ATTRIBUTE_PROJECT_TREE_PATH] = "Design/Distance Labels"
            d[ATTRIBUTE_LABEL_X] = tag[ATTRIBUTE_LABEL_X]
            d[ATTRIBUTE_LABEL_Y] = str(int(n.Y) + 23)
            n.Objects.Add(d)

            # Create another lable for adjustment tags
            if diff_val is not None:
                distance = int(tag[ATTRIBUTE_DISTANCE]) + diff_sign * diff_val
                distance = f"{round(distance / 100):,}".replace(",", ".")
                abs2_str = f"Abs2: {distance}"
                abs2_str = abs2_str + " " * self.space
                self.space += 1
                d2 = RF.GenericInsideObject("g_distance_label", abs2_str)
                d2[ATTRIBUTE_PROJECT_TREE_PATH] = "Design/Distance Labels"
                d2[ATTRIBUTE_LABEL_X] = tag[ATTRIBUTE_LABEL_X]
                d2[ATTRIBUTE_LABEL_Y] = str(int(n.Y) + 36)
                n.Objects.Add(d2)

    def add_s_tags(self):
        # H2.6 Every Main signal, Subsidiary signal, Stop board, Ends of
        # berthing track (may be with shunt signal sometimes) and BSLB
        # shall be provided with Signal foot tag.

        # S tags
        # Nodes sorted from top to bottom
        for n in sorted(self.railyard.Graph.Nodes, key=lambda n: (n.Y, n.X)):
            if [o for o in n.Objects if o.Subtype in RY_TAG_TYPES]:
                # Skip if there is already a tag here
                continue
            for o in [o for o in n.Objects]:
                if o.Subtype not in RY_MAIN_SIGNAL_TYPES + [
                        "g_sig_shunt_3", "g_stop_board", "g_bslb"]:
                    continue
                # Create signal foot tag
                t = self.create_tag(n, "g_tag_signal_foot",
                                    distance=int(o[ATTRIBUTE_DISTANCE]),
                                    direction=o[ATTRIBUTE_DIRECTION_LEG],
                                    signal=o)
                # Associate signal to created tag
                for o_2 in n.Objects:
                    if o_2.Subtype in RY_SIGNAL_TYPES:
                        o_2["coplaced_tag"] = t.Name
                break

    def add_t_tags(self):
        # T tags
        # Turn out tags are placed in the middle delimiter node of a
        # crossovers (typically there is just one)
        for co in sorted(self.railyard.Areas, key=lambda x: x.Name):
            if co.Subtype != "g_crossover":
                continue
            del_nodes = [n for n in co.Nodes
                         if any(o.Subtype == "g_delim_track_circuit"
                                for o in n.Objects)]
            if len(del_nodes) == 0:
                continue
            # distance of turnout tags should be the midpoint of the points
            # that make up the crossover
            distance = get_crossover_distance(co)
            n = sorted(del_nodes, key=lambda x: x.X)[int(len(del_nodes)/2)]
            t = self.create_tag(n, "g_tag_tin_discrimination", distance=distance)
            t[ATTRIBUTE_ROTATION] = "0"


    def add_n_tags_for_berthing_sections(self):
        # Create extra N tag when there is no signal at the end of
        # the berthing section
        for bls in sorted(
                a for a in self.railyard.Areas
                if a.Subtype == "g_berthing_line_section"):
            for inward_node_index in inward_border_iterator(bls):
                node = inward_node_index.Node
                has_delimiter = any(
                    o.Subtype in RY_BERTHING_LINE_SECTION_DELIMITER_TYPES
                    for o in node.Objects)
                if has_delimiter:
                    continue
                # We must add a tin delimiting normal
                # tag (https://github.com/BHEPL/ir_kavach/issues/57)
                t = self.create_tag(node, "g_tag_normal_tin_delimiting",
                                  direction=str(inward_node_index.Index))
                t[ATTRIBUTE_ORIGIN] = (
                    "Additional N tag added at the end of a berthing section "
                    "where there is no signal.")

    def add_n_tags_200m_before_signals(self):
        se = SegmentExplorer(self.railyard)
        edge_splits = list()
        dimension_nodes = list()
        dimension_edges = list()
        whitespace = ""
        # Create tag 200m before each main signal
        for n in sorted(self.railyard.Graph.Nodes, key=lambda n: (n.Y, n.X)):
            for o in [o for o in n.Objects]:
                if o.Subtype not in RY_MAIN_SIGNAL_TYPES:
                    continue
                # Find the (x, y) positions where new nodes should be added
                # (could be multiple positions if there are trailing points)
                for edge, pos, increasing in se.get_positions(
                        n, int(o[ATTRIBUTE_DIRECTION_LEG]), 200,
                        forwards=False, diverging=False):
                    if pos is None:
                        UtilityAPI.LogWarning(
                            f"No N tag could be added for signal {o.Name}.")
                        continue
                    x = pos[0]
                    y = pos[1]
                    offset = 100 * 200 * (-1 if increasing else 1)

                    # Create new node
                    node = RF.PassageNode("N-tag node X=%i Y=%i" % (x, y))
                    node[ATTRIBUTE_X] = str(x)
                    node[ATTRIBUTE_Y] = str(y)
                    # Add N tag in the new node
                    distance = int(o[ATTRIBUTE_DISTANCE]) + offset
                    ntag = self.create_tag(node, "g_tag_normal_before_signal",
                               distance=distance,
                               direction=o[ATTRIBUTE_DIRECTION_LEG],
                               signal=o)
                    ntag[ATTRIBUTE_ORIGIN] = "N tag added 200m before signal."
                    edge_splits.append((edge, node))

                    # Create 'dimension line' between the signal and the N tag.
                    # The line is created above the objects, as per issue #47.
                    x1 = int(n[ATTRIBUTE_X])
                    y1 = int(n[ATTRIBUTE_Y]) - 35
                    node1 = RF.EndNode("Node X=%i Y=%i" % (x1, y1))
                    node1[ATTRIBUTE_X] = str(x1)
                    node1[ATTRIBUTE_Y] = str(y1)
                    dimension_nodes.append(node1)
                    index1 = RF.NodeIndex(node1, 0)

                    x2 = x
                    y2 = y - 35
                    node2 = RF.EndNode("Node X=%i Y=%i" % (x2, y2))
                    node2[ATTRIBUTE_X] = str(x2)
                    node2[ATTRIBUTE_Y] = str(y2)
                    dimension_nodes.append(node2)
                    index2 = RF.NodeIndex(node2, 0)

                    distance_label = "200m" + whitespace
                    whitespace = whitespace + " "
                    d = RF.GenericInsideObject("g_distance_label",
                                               distance_label)
                    d[ATTRIBUTE_PROJECT_TREE_PATH] = "Design/Distance Labels"
                    d[ATTRIBUTE_LABEL_X] = str(int((x1 + x2)/2))
                    d[ATTRIBUTE_LABEL_Y] = str(int(y2-20))
                    node2.Objects.Add(d)

                    edge = RF.Edge(index1, index2)
                    r_arrow = RF.GenericInsideObject("g_arrow_right", o.Name +
                                                     "R arrow")
                    r_arrow[ATTRIBUTE_PROJECT_TREE_PATH] = "Design/Arrows"
                    l_arrow = RF.GenericInsideObject("g_arrow_left", o.Name +
                                                     "L arrow")
                    l_arrow[ATTRIBUTE_PROJECT_TREE_PATH] = "Design/Arrows"
                    if x2 > x1:
                        edge.Positive = index2
                        node1.Objects.Add(l_arrow)
                        node2.Objects.Add(r_arrow)
                    else:
                        edge.Positive = index1
                        node1.Objects.Add(r_arrow)
                        node2.Objects.Add(l_arrow)
                    dimension_edges.append(edge)

        # Update railyard with new edges
        self.railyard = segment_lib.split_edges(
            self.railyard, edge_splits,
            dimension_nodes, dimension_edges)
        return dimension_edges

    def add_n_tags_call_on(self):
        se = SegmentExplorer(self.railyard)
        edge_splits = list()
        # N tags for calling on signals.
        #   https://github.com/BHEPL/ir_kavach/issues/5
        for path in self.railyard.Paths:
            if not (path.Subtype == "g_line" and "MAIN" in path.Name.upper()):
                continue
            calling_on_nodes = {}
            not_bsl = True
            for o in list(ObjectIter(path)):
                if o.Subtype == "g_sig_calling_on":
                    calling_on_nodes[o] = self.railyard.RailyardObjectToNodes(o)[0]
                if o.Subtype == "g_bslb":
                    not_bsl = False
            # 1. If BSLB signal is NOT present on any specific Main line, then,
            #    On that Main line, place N tag at 180 m or BOP distance.
            #   (BOP distance takes the priority).
            if not_bsl:
                for o in calling_on_nodes:
                    distance = min(180, int(o["field_bop_distance"])
                        if o["field_bop_distance"] is not None else 180)

                    _, (tag, edge, new_node) = self.create_tag_at_distance(
                        se,
                        o, calling_on_nodes[o], "g_tag_normal",
                        distance, forwards=True)
                    if tag:
                        edge_splits.append((edge, new_node))
            else:
                # 2. If BSLB signal is present on any specific Main Line, then,
                # on that Main Line:
                # a. If BSLB is there at BOP, then place S tag at 180m or
                #    according to the
                #    actual BOP distance from the calling-on-signals. (BOP takes
                #    the priority)
                # b. If BSLB is NOT there at BOP, then place N tag at 180 m or
                #    according to
                #    the field BOP distance from the calling-on-signals. (BOP
                #    takes the priority)
                for o in calling_on_nodes:
                    bop_node = get_bop_node(o, calling_on_nodes[o], path)
                    if bop_node is None:
                        UtilityAPI.LogNote(
                            "No BOP node could be found for "
                            f"calling-on-signal {o.Name} on line {path.Name}.")
                        continue
                    bslb_at_bop = any(obj.Subtype == "g_bslb"
                                      for obj in bop_node.Objects)
                    distance = min(180, int(o["field_bop_distance"])
                        if o["field_bop_distance"] is not None else 180)

                    if bslb_at_bop:
                        _, (tag, edge, new_node) = self.create_tag_at_distance(
                            se,
                            o, calling_on_nodes[o], "g_tag_signal_foot",
                            distance, forwards=True)
                        if tag:
                            edge_splits.append((edge, new_node))
                    else:
                        _, (tag, edge, new_node) = self.create_tag_at_distance(
                            se,
                            o, calling_on_nodes[o], "g_tag_normal",
                            distance, forwards=True)
                        if tag:
                            edge_splits.append((edge, new_node))

        # Update railyard with new edges
        self.railyard = segment_lib.split_edges(
            self.railyard, edge_splits, list(), list())


    def add_x_tags(self):
        se = SegmentExplorer(self.railyard)
        edge_splits =  list()
        # X tags
        # For dead ends and sand humps add two X tags, 10m and 20m from the
        # closest signal or stop board facing away from the object
        for path_triple in DirObj2DirObjPaths(
                self.railyard,
                # From
                gType=[RY_DEAD_END, RY_SAND_HUMP],
                # To
                gTypeEnd=RY_SIGNAL_TYPES,
                beginFacing=None,
                endFacing=True,
                branch=False).generate():
            start_ni, edges, end_ni = path_triple
            if not without_object(self.railyard, path_triple,
                                  RY_MAIN_SIGNAL_TYPES):
                continue
            o = [o for o in end_ni.Node.Objects if (
                o.Subtype in RY_SIGNAL_TYPES and
                o[ATTRIBUTE_DIRECTION_LEG] != str(end_ni.Index))][0]
            # Find the (x, y) positions 10 and 20 meters from end
            for delta in (10, 20):
                ok = False
                for edge, pos, increasing in se.get_positions(
                        end_ni.Node, 1-end_ni.Index, delta,
                        forwards=False):
                    x = pos[0]
                    y = pos[1]
                    offset = 100 * delta * (-1 if increasing else 1)

                    # Create new node
                    node = RF.PassageNode(f"X-tag node X={x} Y={y}")
                    node[ATTRIBUTE_X] = str(x)
                    node[ATTRIBUTE_Y] = str(y)
                    # Add X tag in the new node
                    tag = self.create_tag(
                        node, "g_tag_exit",
                        distance=int(o[common.ATTRIBUTE_DISTANCE]) + offset,
                        direction=str(1-int(o[ATTRIBUTE_DIRECTION_LEG])))
                    edge_splits.append((edge, node))
                    ok = True
                    for obj in start_ni.Node.Objects:
                        if not ok:
                            UtilityAPI.LogWarning(
                                f"No X tag {delta} could be added for signal {o.Name}.")
                            continue

        # Add X tags for siding line that do not have any main signals or stop boards
        # At two X tags, 10m and 20m from the relevant switch.
        for path in self.railyard.Paths:
            if is_siding_line(path):
                if any(obj.Subtype in RY_MAIN_SIGNAL_TYPES + ["g_stop_board"]
                       for obj in DirObjectIter(path, facing=None)):
                    continue
                switches = list(SwitchIter(path, diverging=None))
                if len(switches) == 0:
                    continue
                elif len(switches) > 1:
                    UtilityAPI.LogWarning(
                        f"Multiple switches found on siding line {path.Name}, "
                        "cannot add X tags.")
                    continue

                sw = switches[0]
                node = self.railyard.RailyardObjectToNodes(sw)[0]
                ref_obj = sw
                ref_obj[ATTRIBUTE_DIRECTION_LEG] = '0' if sw in SwitchIter(
                    path, diverging=True) else '1'
                _, (tag, edge, new_node) = self.create_tag_at_distance(
                    se,
                    ref_obj, node, "g_tag_exit", 10, forwards=False)
                if tag:
                    edge_splits.append((edge, new_node))
                _, (tag, edge, new_node) = self.create_tag_at_distance(
                    se,
                    ref_obj, node, "g_tag_exit", 20, forwards=False)
                if tag:
                    edge_splits.append((edge, new_node))

        # Update railyard with new edges
        self.railyard = segment_lib.split_edges(
            self.railyard, edge_splits, list(), list())


    def add_d_tags(self):
        se = SegmentExplorer(self.railyard)
        edge_splits = list()
        # D tags
        # Add D tags 10m before dead ends and sand humps, if they do not have
        # an associated X tag.
        for node in self.railyard.Graph.Nodes:
            for obj in node.Objects:
                if ((obj.Subtype not in [RY_DEAD_END, RY_SAND_HUMP] or
                     [o for o in node.Objects if o.Subtype in RY_TAG_TYPES])):
                    continue
                # Find the (x, y) position 10m from the dead end
                if obj.Subtype == RY_SAND_HUMP:
                    tag_dir = int(obj[ATTRIBUTE_DIRECTION_LEG])
                elif obj.Subtype == RY_DEAD_END:
                    tag_dir = 0
                for edge, pos, increasing in se.get_positions(
                        node, tag_dir, 10, forwards=True):
                    if pos is None:
                        UtilityAPI.LogWarning(
                            f"No D tag could be added for object {obj.Name}.")
                        continue
                    x = pos[0]
                    y = pos[1]
                    offset = 100 * 200 * (1 if increasing else -1)
                    # Create new node
                    node = RF.PassageNode("D-tag node X=%i Y=%i" % (x, y))
                    node[ATTRIBUTE_X] = str(x)
                    node[ATTRIBUTE_Y] = str(y)
                    # Add D tag in the new node
                    if increasing:
                        tag_type = "g_stop_tag_right"
                    else:
                        tag_type = "g_stop_tag_left"
                    tag = self.create_tag(
                        node, tag_type,
                        distance=int(obj[common.ATTRIBUTE_DISTANCE]) + offset,
                        direction=str(1))
                    edge_splits.append((edge, node))

        # Update railyard with new edges
        self.railyard = segment_lib.split_edges(
            self.railyard, edge_splits, list(), list())

    def add_g_tags(self):
        se = SegmentExplorer(self.railyard)
        edge_splits = list()
        # G tags
        def get_left_index(node):
            e0 = self.railyard.Graph.Edges[RF.NodeIndex(node, 0)]
            e1 = self.railyard.Graph.Edges[RF.NodeIndex(node, 1)]
            next0 = e0.Other(e0.NodeIndex(node)).Node
            next1 = e1.Other(e1.NodeIndex(node)).Node
            x0 = int(next0[ATTRIBUTE_X])
            x1 = int(next1[ATTRIBUTE_X])
            if x0 < x1:
                return 0
            return 1

        def get_line_direction(line):
            arrows = [obj for obj in ObjectIter(line)
                      if obj.Subtype == "g_line_arrow"]
            if all([isPositive(arr, self.railyard) for arr in arrows]):
                return "RIGHT"
            elif all([not isPositive(arr, self.railyard) for arr in arrows]):
                return "LEFT"
            else:
                return "BIDIRECTIONAL"

        added_nodes = set()
        lc_to_lines_with_left = set()
        lc_to_lines_with_right = set()
        for n in self.railyard.Graph.Nodes:
            for o in n.Objects:
                if o.Subtype != RY_LEVEL_CROSSING_TRACK:
                    continue
                for area in self.railyard.Areas:
                    if area.Subtype == "g_level_crossing" and n in area.Nodes:
                        lc = area
                        break
                left_index = get_left_index(n)
                right_index = 1 - left_index
                distance_meters = 600
                # Create left and right tag(s)
                for tag_type, index in [("g_tag_gate_left", right_index),
                                        ("g_tag_gate_right", left_index)]:
                    skip = False
                    for edge, pos, increasing in se.get_positions(
                            n, index, distance_meters,
                            forwards=True, diverging=None):
                        if pos is None:
                            UtilityAPI.LogWarning(
                                f"No {tag_type} tag could be added for level "
                                f"crossing {o.Name}.")
                            continue
                        x = pos[0]
                        y = pos[1]
                        offset = 100 * distance_meters * (1 if  increasing else -1)

                        # Create new node
                        node_name = (f"{tag_type.replace('g_tag_', '').upper()}-tag "
                                     f"node X={x} Y={y}")
                        if node_name in added_nodes:
                            # Already added
                            continue
                        new_node = RF.PassageNode(node_name)
                        new_node[ATTRIBUTE_X] = str(x)
                        new_node[ATTRIBUTE_Y] = str(y)
                        added_nodes.add(node_name)

                        # Add tag to the new node
                        tag = self.create_tag(
                            new_node, tag_type,
                            distance=int(o[ATTRIBUTE_DISTANCE]) + offset,
                            direction=str(1-index))
                        for path in self.railyard.Paths:
                            if path.Subtype == "g_line" and edge in path.Iterator:
                                line = path
                                # For directional lines, only keep tags in the same
                                # direction as the line.
                                if get_line_direction(line) != "BIDIRECTIONAL":
                                    if (tag_type == "g_tag_gate_left" and
                                        get_line_direction(line) == "RIGHT" or
                                        tag_type == "g_tag_gate_right" and
                                        get_line_direction(line) == "LEFT"):
                                        skip = True
                                # Add at most one tag type per line per LC to avoid
                                # duplication.
                                if not skip:
                                    if tag_type == "g_tag_gate_left":
                                        if (lc, line) in lc_to_lines_with_left:
                                            skip = True
                                        else:
                                            lc_to_lines_with_left.add((lc, line))
                                    if tag_type == "g_tag_gate_right":
                                        if (lc, line) in lc_to_lines_with_right:
                                            skip = True
                                        else:
                                            lc_to_lines_with_right.add((lc, line))
                        if not skip:
                            edge_splits.append((edge, new_node))

        # Update railyard with new edges
        self.railyard = segment_lib.split_edges(
            self.railyard, edge_splits, list(), list())

    def compute_offset_to_border_sig(self, border_sig, ref_sw, offset_m, path):
        '''
        When placing an A tag and its relevant tags. Some cases, they are placed 
        at a certain distance from a reference switch (ref_sw).
        In this case we use border_sig as the new reference object to
        place the tags. Thus, we need to adjust the offset accordingly.

        Note tha this function is not used for bidirectional lines.
        '''
        if is_bidirectional_line(path):
            UtilityAPI.LogError(
                "compute_offset_to_border_sig should not be used for bidirectional lines.")
            return None, None, None

        sw_pos_cm = int(ref_sw[common.ATTRIBUTE_DISTANCE])
        border_sig_pos_cm = int(border_sig[common.ATTRIBUTE_DISTANCE])

        border_sig_is_facing = border_sig in list(DirObjectIter(path, facing=True))
        line_increases = is_line_increasing(path)
        offset_sign = 1 if (line_increases == border_sig_is_facing) else -1
        potential_pos_cm = sw_pos_cm + int(round(offset_sign * offset_m * 100))

        offset_from_border_cm = potential_pos_cm - border_sig_pos_cm
        new_offset_m = round(abs(offset_from_border_cm) / 100)

        if line_increases:
            forwards = (offset_from_border_cm > 0) if border_sig_is_facing else (offset_from_border_cm < 0)
        else:
            forwards = (offset_from_border_cm < 0) if border_sig_is_facing else (offset_from_border_cm > 0)
        return new_offset_m, forwards, potential_pos_cm    

    def add_a_tags(self):
        se = SegmentExplorer(self.railyard)
        edge_splits = list()
        # Add A tags
        # https://github.com/BHEPL/ir_kavach/issues/22
        for path in self.railyard.Paths:
            if path.Subtype != "g_line" or "LOOP" in path.Name.upper() or is_siding_line(path):
                continue

            # relevnat home or advanced signal on the line
            relevant_sig = None
            line_is_bidirectional = is_bidirectional_line(path)

            # Each line need at most one relevant signal,
            # We do not consider multiple relevant signals on the same line.

            b_signal_with_distance_diff = True
            border_sig = None
            diff_val = 0

            for sig in ObjectIter(path):
                if sig["distance_difference"]:
                    diff_val = round(int(sig["distance_difference"]))
                    border_sig = sig
                    if line_is_bidirectional:
                        home_sig = get_opposing_home_signal(sig, path)
                        if home_sig:
                            relevant_sig = home_sig
                            b_signal_with_distance_diff = True

                            break
                    else:
                        relevant_sig = get_adv_signal(path, sig)
                        if relevant_sig:
                            break
                    if relevant_sig:
                        break

            if line_is_bidirectional and b_signal_with_distance_diff is False:
                UtilityAPI.LogWarning(f"No opposing home signal with distance difference found for path: {path.Name}")
                continue

            if not relevant_sig:
                UtilityAPI.LogWarning(f"No opposing home or advanced starter found for path: {path.Name}")
                continue

            # For Stations in which Advance Stater Signals are not present, then we
            # need to apply below rule for placing A tags:
            # On a particular track with no Advanced Starter, the last converging
            # point should be considered and from that point place first N tag at
            # 120 mtrs, second N tag at 50 mtrs from first tag and then place A tag
            # at 150 mtrs and then L tag at 150 mtrs.
            if relevant_sig.Subtype  == "g_point":
                last_sw = relevant_sig
                new_offset_m, forwards, potential_pos_cm  = self.compute_offset_to_border_sig (
                    border_sig, relevant_sig, 120, path)                
                border_sig_node = self.railyard.RailyardObjectToNodes(border_sig)[0]

                # Create N tag at 120m from last switch
                ok, (ntag, edge, new_node) = self.create_tag_at_distance(
                    se, border_sig, border_sig_node, "g_tag_normal",
                    new_offset_m, forwards=forwards)
                if ntag:
                    edge_splits.append((edge, new_node))

                # Create N tag at 50m from first N tag
                new_offset_m, forwards, potential_pos_cm  = self.compute_offset_to_border_sig (
                    border_sig, relevant_sig, 120 + 50, path)
                
                ok, (ntag, edge, new_node) = self.create_tag_at_distance(
                    se, border_sig, border_sig_node, "g_tag_normal",
                    new_offset_m, forwards=forwards)
                if ntag:
                    edge_splits.append((edge, new_node))

                # Distances to try
                # If incase, there is any other tag / LC gate / other objects with
                # in +/- 50 meters of recommended position of A tag, we prefer to move
                # the tag away to 200 / 250 meters from the recommended point to place
                # the tag.
                preferred_distances_m = [150 + 170]
                for i in range(200, 301):
                    preferred_distances_m.append(170 + i)
                tag_created = False
                for dist_m in preferred_distances_m:

                    new_offset_m, forwards, potential_pos_cm  = self.compute_offset_to_border_sig (
                        border_sig, last_sw, dist_m, path)
                                        
                    # Check if this position is safe (more than 50m away from other obstacles)
                    if is_position_safe(path, potential_pos_cm):
                        # If safe, create the tag and exit the loop
                        diff_sign = 1 if (potential_pos_cm > int(last_sw[common.ATTRIBUTE_DISTANCE])) else -1

                        ok, (tag, edge, new_node) = self.create_tag_at_distance(
                            se, border_sig, border_sig_node, "g_tag_adjustment", new_offset_m,
                            forwards=forwards, diff_val=diff_val, diff_sign=diff_sign)
                        if tag:
                            edge_splits.append((edge, new_node))

                        # Immediately after A tag, L tag is to be placed at 150-meter + diff_val distance.
                        # Direction of L tag should be the direction of the movement.
                        l_offset_m = dist_m + 150 + int(diff_val/100)

                        new_offset_m, forwards, potential_pos_cm  = self.compute_offset_to_border_sig (
                            border_sig, last_sw, l_offset_m, path)
                        _, (tag1, edge, new_node) = self.create_tag_at_distance(
                            se, border_sig, border_sig_node, get_tag_type(border_sig),
                            new_offset_m, forwards=forwards)
                        if tag1:
                            edge_splits.append((edge, new_node))
                        if ok:
                            UtilityAPI.LogNote(f"Created A-tag  {tag.Name} on {path.Name}, based on border signal {border_sig.Name}.")
                            tag_created = True
                            break
                if not tag_created:
                    UtilityAPI.LogWarning(f"Could not find a safe position to create A-tag for {relevant_sig.Name} on {path.Name}.")

            else:
                # Distances to try
                # If incase, there is any other tag / LC gate / other objects with
                # in +/- 50 meters of recommended position of A tag, we prefer to move
                # the tag away to 200 / 250 meters from the recommended point to place
                # the tag.

                if line_is_bidirectional:
                    preferred_distances_m = [200]
                    for i in range(200, 301):
                        preferred_distances_m.append(200 + i)
                else:                    
                    preferred_distances_m = [150]
                    for i in range(200, 301):
                        preferred_distances_m.append(150 + i)

                tag_created = False
                for dist_m in preferred_distances_m:
                    # Calculate the potential tag position in cm
                    relevant_signal_dist_cm = int(relevant_sig[common.ATTRIBUTE_DISTANCE])
                    offset_cm = dist_m * 100

                    # Place the tag before opposite home signal on bidirectional line
                    # Or place the tag after advanced starter on unidirectional line                    
                    same_dir = is_line_increasing(path) == (relevant_sig in list(DirObjectIter(path, facing=True)))
                    if line_is_bidirectional:
                        offset_sign = -1 if same_dir else 1
                    else:
                        offset_sign = 1 if same_dir else -1
                        
                    potential_pos_cm = relevant_signal_dist_cm + offset_sign * offset_cm

                    # Check if this position is safe (more than 50m away from other obstacles)
                    if is_position_safe(path, potential_pos_cm):
                        # If safe, create the tag at potential position
                        forward_in_line = True if not line_is_bidirectional else False
                        node = self.railyard.RailyardObjectToNodes(relevant_sig)[0]
                        diff_sign = 1 if (potential_pos_cm > relevant_signal_dist_cm) else -1

                        ok, (tag, edge, new_node) = self.create_tag_at_distance(
                            se, relevant_sig, node, "g_tag_adjustment",
                            dist_m, forwards=forward_in_line, diff_val=diff_val,
                            diff_sign=diff_sign)
                        if tag:
                            edge_splits.append((edge, new_node))
                        # Immediately after A tag, L tag is to be placed at 150-meter +- diff_val distance.
                        # Direction of L tag should be the direction of the movement.
                        ok, (tag, edge, new_node) = self.create_tag_at_distance(
                            se, relevant_sig, node, get_tag_type(border_sig),
                            dist_m + 150 + int (diff_val / 100), forwards=forward_in_line)
                        if tag:
                            edge_splits.append((edge, new_node))
                        if ok:
                            UtilityAPI.LogNote(f"Created A-tag  {tag.Name} on {path.Name}, based on border signal {border_sig.Name}.")
                            tag_created = True
                            break
                if not tag_created:
                    UtilityAPI.LogWarning(f"Could not find a safe position to create A-tag for {relevant_sig.Name} on {path.Name}.")

        # Update railyard with new edges
        self.railyard = segment_lib.split_edges(
            self.railyard, edge_splits, list(), list())


    def add_n_tags_1000m(self):
        se = SegmentExplorer(self.railyard)
        edge_splits = list()
        # If > 1 km distance between any normal tags, place extra N-tags at
        # midpoints, starting from the first g_tag_normal as the reference point.
        # By default, Normal tag should be place at every 1000m distance.
        # If incase, there is a signal / exit / any other tag with in +/- 20 meters
        # of this first condition, it is suggested to merge this signal / exit with
        # normal tag. That means, we can ignore normal tag if there is any placement
        # for any other tag within +/- 20 meters distance.
        # https://github.com/BHEPL/ir_kavach/issues/10

        # Collect a dictionary with all normal tags per line
        # line -> [(ntag, signal_obj, distance), ...]
        dict_normal_tags = defaultdict(list)
        for line in self.railyard.Paths:
            if line.Subtype != "g_line":
                continue
            for n in nodeIter(line):
                for o in n.Objects:
                    if o.Subtype in RY_TAG_1000M:
                        distance = int(o[ATTRIBUTE_DISTANCE])
                        if distance > 0:
                            dict_normal_tags[line].append((o, n, distance))

        # Create midpoint N-tags using the dictionary of previously created tags
        tag_type = "g_tag_normal"
        for line, ntag_list in dict_normal_tags.items():
            if len(ntag_list) < 2:
                continue

            # Sort by X-coordinate to ensure order left to right
            ntag_list.sort(key=lambda x: float(x[1][ATTRIBUTE_X]))

            for idx in range(len(ntag_list) - 1):
                current_ntag, current_node, current_dist = ntag_list[idx]
                next_ntag, next_node, next_dist = ntag_list[idx + 1]
                if current_dist < 0 or next_dist < 0:
                    UtilityAPI.LogWarning("Unknown distance between %s and %s." %(
                        current_ntag.Name, next_ntag.Name))
                    continue

                # Distances
                distance_between = abs(next_dist - current_dist)
                max_dist = 100000  # 1 km = 1000 m = 100000 cm

                # Only create midpoint if distance > 1 km
                if distance_between <= max_dist:
                    continue
                start_dist = current_dist
                num_segments = math.ceil(distance_between / max_dist)
                num_new_tags = int(num_segments) - 1

                if num_new_tags <= 0:
                    continue
                new_segment_len = distance_between / num_segments

                for j in range(1, num_new_tags + 1):
                    travel_distance = j * new_segment_len
                    if start_dist < next_dist:
                        new_tag_dist = int(round(start_dist +
                                                 travel_distance))
                    else:
                        new_tag_dist = int(round(start_dist -
                                                 travel_distance))

                    # Skip creating tag if any tag exists within ±20 m
                    too_close = False
                    # Check against all tags on this line, not just N-tags
                    for obj in ObjectIter(line):
                        if obj.Subtype in RY_TAG_TYPES:
                            existing_dist = int(obj[ATTRIBUTE_DISTANCE])
                            if abs(existing_dist - new_tag_dist) <= 2000:
                                too_close = True
                                break
                    if too_close:
                        continue

                    # Calculate corrected distance from start_signal
                    # start_dist is the distance of start_tag (in
                    # cm) travel_distance is the distance from
                    # start_tag to new tag we need to calculate total
                    # distance from start_signal to new tag
                    
                    # take one signal as the reference signal
                    ref_sig = next((o for o in ObjectIter(line) if o.Subtype in RY_MAIN_SIGNAL_TYPES), None)
                    ref_sig_dist = int(ref_sig[ATTRIBUTE_DISTANCE])
                    distance_increasing = start_dist < next_dist

                    sig_leg = ref_sig[ATTRIBUTE_DIRECTION_LEG]  
                    sig_dist = int(ref_sig[ATTRIBUTE_DISTANCE])
                    if distance_increasing:
                        forward = (new_tag_dist > sig_dist) if sig_leg == '1' else (new_tag_dist < sig_dist)
                    else:
                        forward = (new_tag_dist < sig_dist) if sig_leg == '1' else (new_tag_dist > sig_dist)
                    
                    offset = int(abs(ref_sig_dist - new_tag_dist) / 100)
                    ref_node = self.railyard.RailyardObjectToNodes(ref_sig)[0]  
                    _, (tag, edge, new_node) = self.create_tag_at_distance(
                        se,
                        ref_sig, ref_node , tag_type,
                        offset, forwards=forward)      
                    if tag:
                        edge_splits.append((edge, new_node))
                        UtilityAPI.LogNote("Added extra N-tag %s at distance %im to limit "
                                          "distance between tags below 1000m." %(
                                              tag.Name, new_tag_dist // 100))
                        tag[ATTRIBUTE_ORIGIN] = (
                          "Extra tag to get tag distance below 1000m "
                          "between %s and %s." % (current_ntag, next_ntag))

        # Update railyard with new edges
        self.railyard = segment_lib.split_edges(
            self.railyard, edge_splits, list(), list())


# --------------------
# Main functions
# --------------------

def add_tags(railyard):
    tc = TagCreator(railyard)

    # S tags
    tc.add_s_tags()
    # T tags
    tc.add_t_tags()
    # N tags
    # TODO we should also add N-tags when there is only one tag before the
    # first main signal when entering Kavach area from non-Kavach area
    tc.add_n_tags_for_berthing_sections()
    dimension_edges = tc.add_n_tags_200m_before_signals()
    tc.add_n_tags_call_on()
    # X tags
    tc.add_x_tags()
    # D tags
    tc.add_d_tags()
    # G tags
    tc.add_g_tags()
    # N tags to prevent distances over 1000m
    tc.add_n_tags_1000m()
    # A and L tags
    tc.add_a_tags()
    # Fetch updated railyard
    railyard = tc.railyard

    # Check end result
    if tc.i > tc.i_max:
        UtilityAPI.LogWarning("Too many RFID tag have been added; the IDs are "
                              f"outside of the range (last tag had ID {tc.i}, max "
                              f"is {tc.i_max}).")

    return railyard, dimension_edges


def add_tins(railyard, dimension_edges):
    # Nodes sorted from left to right
    todo = sorted([e for e in railyard.Graph.Edges], key=lambda e: (
        e.NodeIndices[0].Node.X,
        e.NodeIndices[0].Node.Y))
    # do not add TINs to edges used for dimension lines
    done = set(dimension_edges)
    areas = set()
    i, i_max = get_range(common.get_location()["tin_id_range"])

    # Find non-Kavach territory
    j = 0
    for path_triple in DirObj2DirObjPaths(
            railyard,
            # From
            gType=[RY_DEAD_END, RY_SAND_HUMP],
            # To
            gTypeEnd=RY_SIGNAL_TYPES + [RY_DEAD_END],
            beginFacing=None,
            endFacing=True).generate():
        start_ni, edges, end_ni = path_triple
        if not without_object(railyard, path_triple, RY_MAIN_SIGNAL_TYPES):
            continue
        nodes = set()
        for e in edges:
            nodes.update(ni.Node for ni in e.NodeIndices)

        tin = createArea("g_area_non_kavach", "non_kavach_" + str(j),
                         nodes, edges)
        tin[ATTRIBUTE_PROJECT_TREE_PATH] = "Design/TINs"
        j += 1
        railyard.Areas.Add(tin)
        done.update(edges)

    # Add candidate TIN areas
    # Create dummy areas; they will later be replaced by a real TIN area
    # when we have figured out which color they should have
    for bs in (bs for bs in railyard.Areas
               if bs.Subtype == "g_block_section"):
        # Block sections are TIN areas
        area = createArea(RY_TIN_TYPES[-1], "N-" + str(i),
                          nodes=list(), edges=bs.Edges)
        areas.add(area)
        area["ID"] = str(i)
        i += 1
        done.update(area.Edges)
    for edge in todo:
        if edge in done:
            continue
        area = generateArea(
            RY_TIN_TYPES[-1], "N-" + str(i), railyard.Graph, RY_TIN_DELIMITER_TYPES,
            edges=[edge])
        if any(e in done for e in area.Edges):
            # Restrict to edges not done
            edges = [e for e in area.Edges if e not in done]
            nodes = [ni.Node for e in edges for ni in e.NodeIndices]
            a = RF.Graph(RY_TIN_TYPES[-1], "N-" + str(i))
            for n in nodes:
                a.Nodes.Add(n)
            for e in edges:
                a.Edges.Add(e)
            area = a
        areas.add(area)
        area["ID"] = str(i)
        i += 1
        done.update(area.Edges)

    if i > i_max:
        UtilityAPI.LogWarning("Too many TIN areas have been added; the IDs are "
                              f"outside of the range (last tag had ID {i}, max "
                              f"is {i_max}).")

    # Build a mapping: area -> nodes
    area_nodes = {area: set(area.Nodes) for area in areas}

    # Build the subgraph adjacency: areas that share any nodes
    area_neighbors = {area: set() for area in areas}
    for a1 in areas:
        for a2 in areas:
            if a1 == a2:
                continue
            # They share nodes?
            if area_nodes[a1] & area_nodes[a2]:
                area_neighbors[a1].add(a2)

    # Find all edges that are in the "berthing sections"
    berthing_section_edges = set()
    for a in railyard.Areas:
        if a.Subtype == "g_berthing_line_section":
            berthing_section_edges.update(e for e in a.Edges)

    # Now do greedy coloring
    area_color = {}
    # Order in terms of decreasing number of neighbours
    for area in sorted(areas, key=lambda a: len(area_neighbors[a]), reverse=True):
        # Colors of already colored neighbours
        neighbor_colors = {area_color[neighbor]
                           for neighbor in area_neighbors[area]
                           if neighbor in area_color}
        # Berthing section is blue by default
        blue_color = RY_TIN_TYPES.index("g_tin_section_blue")
        if (any((e in berthing_section_edges for e in area.Edges)) and
            not blue_color in neighbor_colors):
            color = blue_color
        else:
            color = 0
            while color in neighbor_colors:
                color += 1
        area_color[area] = color

    # Transform dummy areas to TIN areas, with colors
    for area, color in area_color.items():
        if color >= len(RY_TIN_TYPES):
            UtilityAPI.LogWarning(f"Graph coloring failed. Area {area.Name} has "
                                  "the same color as a neighbouring area.")
            color = 0
        tin = createArea(RY_TIN_TYPES[color], area.Name, area.Nodes, area.Edges)
        tin[ATTRIBUTE_PROJECT_TREE_PATH] = "Design/TINs"
        x, y = suitable_label_position(area.Edges)
        tin[ATTRIBUTE_LABEL_X] = str(x)
        tin[ATTRIBUTE_LABEL_Y] = str(y)
        tin["ID"] = area["ID"]
        railyard.Areas.Add(tin)


# ------------------------------------------
# Interface
# ------------------------------------------

def generate(ryd, table_storage):
    """
    Add Kavach RFID tags and TINs.

    This module is trying to follow the guidelines in
    "RFID & TIN Layout Guidelines.pdf".
    """
    ryd, dimension_edges = add_tags(ryd)
    add_tins(ryd, dimension_edges)
    return ryd
