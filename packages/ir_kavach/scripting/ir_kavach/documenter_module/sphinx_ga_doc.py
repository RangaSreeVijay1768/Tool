# {copyright_header}
"""
Prover iLock Documenter top level script to generate GA documentation

Generate GA documentation for Sphinx documentation system.
"""

# ----------------------------------------------------------------
# Imports
# ----------------------------------------------------------------

import iLock_CDP_doc_gen.ga2sphinx

# ----------------------------------------------------------------
# Constants
# ----------------------------------------------------------------

EXCL_PACKAGES = ['excel',
                 'iLock_CDP_doc_gen',
                 'iLock_Geography',
                 'pretty_print',
                 'csvconfig']

# ----------------------------------------------------------------
# Generate GA documentation
# ----------------------------------------------------------------

iLock_CDP_doc_gen.ga2sphinx.main(
    excluded_packages=EXCL_PACKAGES)