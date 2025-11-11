
# System libs
import os

import LayoutEditorAPI
import ProjectAPI
import UtilityAPI

railyard = LayoutEditorAPI.CurrentRailyard
folder = os.path.join(ProjectAPI.Location, "lcf_output")
if not os.path.isdir(folder):
    os.mkdir(folder)
    UtilityAPI.LogNote("Created directory %s" % folder)
path = os.path.join(folder, "railyard.lcf")
LayoutEditorAPI.DumpNativeLCFProject(railyard, path)
