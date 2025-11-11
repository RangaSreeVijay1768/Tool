import UtilityAPI
import LayoutEditorAPI
import RailyardFactory

from .lcf.geotypes import RY_LOCATION_TYPE

ATTRIBUTE_DISTANCE = "Distance"
ATTRIBUTE_LENGTH = "Length"
ATTRIBUTE_SOURCE_SIGNAL = "Source_signal"
ATTRIBUTE_INCREASING = "Increasing"


def get_location():
    # The main location can be found in the station section
    station_sections = [a
                        for a in LayoutEditorAPI.CurrentRailyard.Areas
                        if a.Subtype == "g_station_section"]
    if len(station_sections) != 1:
        UtilityAPI.LogError("The station section has not been calculated properly.")
        return RailyardFactory.GenericInsideObject(RY_LOCATION_TYPE, "Dummy")
    station_section = station_sections[0]

    # Find all locations
    locations = [
        o
        for n in LayoutEditorAPI.CurrentRailyard.Graph.Nodes
        for o in n.Objects
        if (o.Subtype in RY_LOCATION_TYPE and
            n in station_section.Nodes)]
    if len(locations) == 1:
        return locations[0]
    else:
        UtilityAPI.LogError("Could not find a unique main 'g_obj_location' object "
                            "in the station section. "
                            "Found " + ", ".join(l.Name for l in locations))
        return RailyardFactory.GenericInsideObject(RY_LOCATION_TYPE, "Dummy")
