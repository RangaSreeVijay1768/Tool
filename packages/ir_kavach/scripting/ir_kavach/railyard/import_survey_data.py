import os
import xlrd
import sys

import ProjectAPI
import UtilityAPI
from PredefinedAttributes import (
    ATTRIBUTE_PROJECT_TREE_PATH,
    ATTRIBUTE_LABEL_X,
    ATTRIBUTE_LABEL_Y,
    ATTRIBUTE_X,
    ATTRIBUTE_Y)
import RailyardFactory as RF

from lcf_utils.tables import make_lcf_table
from iLock_Geography.geo_algorithms import ObjectIter

from ..lcf.geotypes import (
  RY_DISTANCE_OBJECT_TYPES,
  RY_SHUNT_SIGNAL_TYPES,
  RY_SIGNAL_TYPES,
  RY_SWITCH_TYPE,
  RY_STOP_BOARD,
  RY_DEAD_END,
  RY_BSLB,
  RY_SAND_HUMP,
  RY_VDU_PANEL,
  RY_DISTANCE_MARKER,
  RY_LEVEL_CROSSING,
  RY_LEVEL_CROSSING_TRACK)

from ..common import ATTRIBUTE_DISTANCE

CONFIG_DIR = os.path.join(ProjectAPI.Location, "config")

ANONYMOUS_USERTYPES = {
    "SB": RY_STOP_BOARD,
    "DEAD END": RY_DEAD_END,
    "DE": RY_DEAD_END,
    "BSLB": RY_BSLB,
    "SAND HUMP": RY_SAND_HUMP
    }


def find_smallest_y(railyard):
    result = float("inf")
    for node in railyard.Graph.Nodes:
        if node.Y < result:
            result = node.Y
    return result


def matching_ry_object(data_name, ry_obj_list):
    """
    Given an object name from the survey and a list of railyard objects,
    return the ry object that matches the survey one, based on some renaming
    rules for each user type.
    """

    def possible_names(obj):
        result = [obj.Name]
        if obj.Subtype in RY_SHUNT_SIGNAL_TYPES:
            result.extend(["SH " + obj.Name,
                           "SH-" + obj.Name])
        elif obj.Subtype in RY_SIGNAL_TYPES:
            result.extend(["S" + obj.Name,
                           "S-" + obj.Name])
        elif obj.Subtype == RY_SWITCH_TYPE:
            result.extend([obj.Name.upper(),
                           "P-" + obj.Name.upper(),
                           "P" + obj.Name.upper()])
        elif obj.Subtype == RY_VDU_PANEL:
            result.extend(["Station Building Center"])
        return result

    for obj in ry_obj_list:
        if data_name in possible_names(obj):
            return obj
    return None


def get_index_in_line(sheet, column, row):
    """
    Returns a 0-based index of the occurence of the anonymous distance object
    in the given row in the survey data (expected to correspond to the
    ordering in a line, from left to right).
    """
    anonymous_obj = sheet.cell_value(row, column)
    line_cells = sheet.row_values(row)

    # count occurrences of the anonymous object
    index = 0
    for i, value in enumerate(line_cells):
        if i == column:
            return index
        if value == anonymous_obj:
            index += 1



def normalize_name(name):
    return name.strip().lower().replace(" ", "").replace("_", "").replace("station", "")


def get_line_path(line_cell, railyard):
    for path in railyard.Paths:
        if path.Name == " ".join(line_cell.split()):
            return path
    else:   # no break
        UtilityAPI.LogError("Could not find line with name %s." % line_cell)
        sys.exit()


def main(railyard, table_storage, station_to_id):
    distance_objects = []
    do_to_colocated = dict()
    current_positions = dict()

    for node in railyard.Graph.Nodes:
        colocated = list()
        for obj in node.Objects:
            if obj.Subtype in RY_DISTANCE_OBJECT_TYPES:
                distance_objects.append(obj)
                colocated.append(obj)
                do_to_colocated[obj] = colocated
    # also consider outside objects, e.g vdu panels
    for aux_obj in railyard.AuxiliaryObjects:
        if aux_obj.Subtype in RY_DISTANCE_OBJECT_TYPES:
            distance_objects.append(aux_obj)
            do_to_colocated[aux_obj] = []
    # also consider level crossings
    for area in railyard.Areas:
        if area.Subtype == RY_LEVEL_CROSSING:
            distance_objects.append(area)

    project_name = normalize_name(ProjectAPI.Name.lower())
    for filename in os.listdir(CONFIG_DIR):
        if filename.endswith("xlsx") and str(station_to_id[project_name]) in filename:
            file = os.path.join(CONFIG_DIR, filename)
            break
    else:   # no break
        UtilityAPI.LogError("Could not find drone survey information. "
                            "Expected file containing station ID %s in name." % station_to_id[project_name])
        return

    sheet = xlrd.open_workbook(file).sheet_by_index(0)
    for row_num in range(sheet.nrows):
        category_cell = sheet.cell_value(row_num, 2)
        if category_cell == "Description":
            line_cell = sheet.cell_value(row_num, 1)
            for col_num in range(3, sheet.ncols):
                data_cell = sheet.cell_value(row_num, col_num)
                distance_cell = sheet.cell_value(row_num + 1, col_num)
                if data_cell and distance_cell:
                    if not isinstance(data_cell, str):
                        obj_name = str(int(data_cell))
                    else:
                        obj_name = data_cell
                    if obj_name == "Description":
                        continue

                    matching_obj = matching_ry_object(obj_name,
                                                      distance_objects)
                    # handle level crossings by matching the excel entry with
                    # the appropriate instance of g_level_crossing_track
                    if (matching_obj and
                         matching_obj.Subtype == RY_LEVEL_CROSSING):
                        level_crossing = matching_obj
                        matching_obj = None
                        line = get_line_path(line_cell, railyard)
                        for obj in ObjectIter(line):
                            if obj.Subtype == RY_LEVEL_CROSSING_TRACK:
                                for n in level_crossing.Nodes:
                                    for lc_obj in n.Objects:
                                        if lc_obj == obj:
                                            matching_obj = obj
                                            break
                                if matching_obj:
                                    break
                    # to handle objects which do not have a unique name in
                    # the excel
                    if not matching_obj and \
                       obj_name in ANONYMOUS_USERTYPES.keys():
                        line = get_line_path(line_cell, railyard)
                        index = get_index_in_line(sheet, col_num, row_num)
                        i = 0
                        if line.Start.X < line.End.X:
                            left_to_right_edges = line.Iterator
                        else:
                            left_to_right_edges = line.ReverseIterator
                        for edge in left_to_right_edges:
                            for ni in edge.NodeIndices:
                                for obj in ni.Node:
                                    if (obj.Subtype ==
                                            ANONYMOUS_USERTYPES[obj_name]):
                                        if i == index:
                                            matching_obj = obj
                                        else:
                                            i += 1
                            if matching_obj:
                                break

                    if matching_obj:
                        distance = round(distance_cell * 100)
                        current_positions[matching_obj.Name] = distance
                        matching_obj[ATTRIBUTE_DISTANCE] = str(distance)
                        for colocated in do_to_colocated[matching_obj]:
                            if matching_obj == colocated:
                                continue
                            if colocated[ATTRIBUTE_DISTANCE] is None:
                                colocated[ATTRIBUTE_DISTANCE] = str(distance)
                    else:
                        UtilityAPI.LogWarning("Object %s is present in the "
                                              "survey data but was not found "
                                              "in the layout." % obj_name)

    # check that all objects of the RY_DISTANCE_OBJECT union type have had
    # their distance set
    errors = False
    for node in railyard.Graph.Nodes:
        for obj in node.Objects:
            # we allow an exception for dead ends, because they can be used
            # to define non kavach areas
            if obj.Subtype in [RY_DEAD_END, "g_level_crossing_track"]:
                if obj[ATTRIBUTE_DISTANCE] is None:
                    UtilityAPI.LogWarning("Could not find distance data "
                                          "for %s, check that the input file is "
                                          "correctly formatted." % obj.Name)
            elif (obj.Subtype in RY_DISTANCE_OBJECT_TYPES and
                  obj[ATTRIBUTE_DISTANCE] is None):
                UtilityAPI.LogError("Could not find distance data for %s, "
                                    "check that it is named correctly and the "
                                    "input file is correctly formatted." %
                                    obj.Name)
                errors = True
    # also consider outside objects, e.g vdu panels
    for aux_obj in railyard.AuxiliaryObjects:
        if (aux_obj.Subtype in RY_DISTANCE_OBJECT_TYPES and
             aux_obj[ATTRIBUTE_DISTANCE] is None):
            if aux_obj.Subtype == RY_VDU_PANEL:
                UtilityAPI.LogError("Could not find distance data for %s, "
                                    "the expected name for this object is "
                                    "'Station Building Center'." %
                                    aux_obj.Name)
            else:
                UtilityAPI.LogError("Could not find distance data for %s, "
                                    "check that the input file is correctly "
                                    "formatted." %
                                    aux_obj.Name)
    if errors:
        sys.exit()
    return current_positions

    # create a distance marker object for each table entry
    count_x_occurences = {}
    y_coord = int(find_smallest_y(railyard)) - 100
    for node in railyard.Graph.Nodes:
        for obj in list(node.Objects):
            if obj.Subtype in RY_DISTANCE_OBJECT_TYPES:
                dist = obj[ATTRIBUTE_DISTANCE]
                if dist is None or dist == "None":
                    continue
                marker_name = "%s  DIST:%s" % (obj.Name, str(dist))
                marker = RF.GenericInsideObject(RY_DISTANCE_MARKER,
                                                marker_name)
                marker[ATTRIBUTE_PROJECT_TREE_PATH] = ('Design/Generated/'
                                                       'Distance Markers')
                x_coord = str(int(node.X))
                UtilityAPI.LogWarning(x_coord)
                marker[ATTRIBUTE_X] = x_coord
                marker[ATTRIBUTE_Y] = str(y_coord)
                if x_coord in count_x_occurences.keys():
                    marker[ATTRIBUTE_LABEL_X] = x_coord
                    marker[ATTRIBUTE_LABEL_Y] = str(y_coord + 10 * count_x_occurences[x_coord])
                    count_x_occurences[x_coord] = count_x_occurences[x_coord] + 1
                else:
                    marker[ATTRIBUTE_LABEL_X] = x_coord
                    marker[ATTRIBUTE_LABEL_Y] = str(y_coord + 30)
                    count_x_occurences[x_coord] = 1
                node.Objects.Add(marker)
                break
