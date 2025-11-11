# {copyright_header}

"""
Prover iLock transition to Tools, phase 1: PiSPEC instantiation
"""

# ------------------------------------------
# Imports
# ------------------------------------------
import LayoutEditorAPI
import UtilityAPI

from ilock_utils.utils import document_time
from ilock_utils.visualization import set_interactive_object
from iLock_Geography import railyard_import
from iLock_Geography.lcf.api import LCFWorkflow

import prover.specification.types as T
import prover.specification.parameters as P
import prover.specification.functions as F



import ir_kavach.railyard.main as railyard_main
import ir_kavach.lcf.tables as lcf_tables
import ir_kavach.lcf.gac as lcf_gac
from . import checks

import GeneratorAPI
GIT = GeneratorAPI.GetAllInstancesTransitive

# ------------------------------------------
# Helpers
# ------------------------------------------

def _set_interactive_simulation_attributes():
    """
    Sets attributes used for interactive simulation.
    - The attribute for "interactive object" is used for objects that
      do not have an immediate representation in the railyard. Typically
      it is used for routes for which the start signal is used as the
      "interactive object". This makes it possible to access the
      interactive features of the route by right-click the start signal.
    """

# ------------------------------------------
# Interface
# ------------------------------------------

def main():
    """
    Adjust railyard, then
    generate OM, GDS, GTS, and GVS PiSPEC instances.
    """
    # The drawn railyard is often not enough and the script railyard.main
    # can be used to finalize the railyard; for example by cleaning
    # up, renaming objects, generating paths and areas, etc.
    #   As a side effect some LCF tables may be generated in the
    # process. This is useful when there are relations between objects
    # that are not easy to express using the ordinary table method
    # framwork but are easy to capture when the involved objects are
    # being generated (typically paths and areas).
    ry, tables = document_time(lambda: railyard_main.setup(),
                               "Time [setup railyard]")

    # Import other configuration data and translate to LCF tables,
    # then append to list 'tables'
    #tables.append()

    # Set up the "LCF workflow" configuration object for collecting
    # lcf configuration from various sources.
    lcf2pis = LCFWorkflow(ry, importedLayout=False,
                          useDefaultTypesFile=True)
    lcf2pis.modifyRailyard(lambda r: r) # Triggers type check
    checks.check_direction_arrows(ry)

    # Read primary LCF tables
    document_time(lambda: lcf_tables.setup(lcf2pis, generated_tables=tables),
                  "Time [setup LCF tables]")

    # Read LCF generic application configuration files
    document_time(lambda: lcf_gac.setup(lcf2pis),
                  "Time [setup LCF GAC]")

    # Do the instantiation based on the configuration collected above
    document_time(lcf2pis.run,
                  "Time [instantiation]")

    checks.main(ry)

    LayoutEditorAPI.CurrentRailyard = ry

    # Post instantiation setup
    _set_interactive_simulation_attributes()


document_time(main,
              "Time [layout.py: main()]")
