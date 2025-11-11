# {copyright_header}

"""
Package entry point: create railyard entities and PiSPEC instantiation rules.
"""

# ------------------------------------------------------------------------------
# Standard libraries imports
# ------------------------------------------------------------------------------
import os.path
import sys
# import clr

# ------------------------------------------------------------------------------
# Prover iLock imports
# ------------------------------------------------------------------------------
import LCFTableAPI
import ProjectAPI
import UtilityAPI

# ------------------------------------------------------------------------------
# Package imports
# ------------------------------------------------------------------------------
from iLock_Geography.geo_algorithms import inObjIter
from iLock_Geography.geo_error import GeoError
from iLock_Geography.lcf import instantiation_helper as inst_helper
from lcf_utils.tables import make_lcf_table

from . import table_methods

from ..typecheck import typedoc


# ------------------------------------------------------------------------------
# Public functions
# ------------------------------------------------------------------------------
@typedoc
def setup(lcf2pis):
    """
    LCF setup. Adds railyard objects and LCF configuration.

    @type lcf2pis: LCFWorkflow
    """
    try:
        pack = ProjectAPI.PackageLocation(ProjectAPI.TopPackage)
        conf = os.path.join(pack, "Prover-iLock-config")

        # 1. Configure PiSPEC instantiation
        lcf2inst = os.path.join(conf, "LCF2Inst.lmc")
        lcf2pis.addInstanceValidationRules(lcf2inst)
        inst_helper.add_default_gds_instantiation(lcf2pis, lcf2inst)
        inst_helper.add_default_gts_instantiation(lcf2pis, lcf2inst)
        inst_helper.add_default_gvs_instantiation(lcf2pis, lcf2inst)
        inst_helper.add_default_gss_instantiation(lcf2pis, lcf2inst)

        # 2. Register table calculation rules
        table_methods.register_table_methods(lcf2pis)
        lcf2pis.addLCF2Tab(os.path.join(conf, "LCF2Tab.lmc"))

        # 3. Setup parameter rules
        lcf2pis.addLCF2Par(os.path.join(conf, "LCF2Par.lmc"))
    except GeoError as e:
        UtilityAPI.LogError(
            "LCF generic application configuration setup failed: %s" % str(e))
        sys.exit()