# {copyright_header}

"""
Constant lists of railyard types

The idea is to abstract from railyard types.
"""

import LayoutEditorAPI
types = LayoutEditorAPI.GetCurrentLCFPackageData()


def resolve_union_type(union_type):
    """ Return list of base types in the given union type. """
    ut = types.GetUnionTypes()[union_type]
    return list((bt for bt in ut.UserBaseTypes))


# Type sets
RY_POINT_TYPES = resolve_union_type("RY_POINT")
RY_SIGNAL_TYPES = resolve_union_type("RY_SIGNAL")
RY_MAIN_SIGNAL_TYPES = resolve_union_type("RY_MAIN_SIGNAL")
RY_SHUNT_SIGNAL_TYPES = resolve_union_type("RY_SHUNT_SIGNAL")
RY_CALLING_ON_SIGNAL_TYPES = resolve_union_type("RY_CALLING_ON_SIGNAL")
RY_AREA_TYPES = resolve_union_type("RY_AREA")
RY_DELIMITER_TYPES = resolve_union_type("RY_DELIMITER")
RY_TRACK_CIRCUIT_DELIMITER_TYPES = resolve_union_type("RY_DELIMITER")
RY_DIRECTION_TYPES = resolve_union_type("RY_DIRECTION")
RY_ROUTE_BUTTON_TYPES = resolve_union_type("RY_ROUTE_BUTTON")
RY_TIN_TYPES = resolve_union_type("RY_TIN")
RY_TIN_DELIMITER_TYPES = resolve_union_type("RY_TIN_DELIMITER")
RY_TAG_TYPES = resolve_union_type("RY_TAG")
RY_TAG_1000M = resolve_union_type("RY_TAG_1000M")
RY_DISTANCE_OBJECT_TYPES = resolve_union_type("RY_DISTANCE_OBJECT")
RY_USER_PLACED_DISTANCE_OBJECT_TYPES = resolve_union_type("RY_USER_PLACED_DISTANCE_OBJECT")


# Type singletons
RY_TRACK_CIRCUIT_TYPE = "g_area_track_circuit"
RY_CROSSOVER_TYPE = "g_crossover"
RY_ORDINAL_TYPE = "g_ordinal"
RY_SWITCH_TYPE = "g_point"
RY_LOCATION_TYPE = "g_obj_location"
RY_STOP_BOARD = "g_stop_board"
RY_DEAD_END = "g_dead_end"
RY_BSLB = "g_bslb"
RY_SAND_HUMP = "g_sand_hump"
RY_VDU_PANEL = "g_vdu_panel"
RY_DISTANCE_MARKER = "g_distance_marker"
RY_LEVEL_CROSSING = "g_level_crossing"
RY_LEVEL_CROSSING_TRACK = "g_level_crossing_track"


# Nested union types
RY_BERTHING_LINE_SECTION_DELIMITER_TYPES = [
    *RY_MAIN_SIGNAL_TYPES, *RY_STOP_BOARD, *RY_SHUNT_SIGNAL_TYPES, "g_tag_normal_tin_delimiting"
]
