# {copyright_header}

"""
Prover iLock Documenter top level script to generate SA documentation

Generate SA documentation for Sphinx documentation system.
"""

# ----------------------------------------------------------------
# Imports
# ----------------------------------------------------------------

import os
import os.path
import iLock_CDP_doc_gen.sa2sphinx


# ----------------------------------------------------------------
# Constants
# ----------------------------------------------------------------

HTML_LADDER = False
HTML_FORMULA = True
LATEX_SKIP_DEFS = True

ATTR_FORMAT = {
    "CodeComment": "%s"
}


# ----------------------------------------------------------------
# Public API
# ----------------------------------------------------------------

def create_dir(name):
    """ Create directory if it doesn't exist. """
    if not os.path.isdir(name):
        os.mkdir(name)
    return name


if HTML_LADDER:
    OUT_DIR = create_dir('doc_SA_sphinx_html_ladder')
    iLock_CDP_doc_gen.sa2sphinx.main(
        DIR_PREFIX=OUT_DIR,
        exclude_instance_table_section=False,
        equation_format_ladder=True,
        exclude_test_cases=False,
        exclude_safety_requirements=False,
        # callback for SA conf data
        saConfigFun=None,
        attrformat=ATTR_FORMAT)  # print code comments along with equations

if HTML_FORMULA:
    OUT_DIR = create_dir('doc_SA_sphinx_html_formula')
    iLock_CDP_doc_gen.sa2sphinx.main(
        DIR_PREFIX=OUT_DIR,
        exclude_instance_table_section=False,
        equation_format_ladder=False,
        exclude_test_cases=False,
        exclude_safety_requirements=False,
        saConfigFun=None,
        attrformat=ATTR_FORMAT)  # print code comments along with equations

if LATEX_SKIP_DEFS:
    OUT_DIR = create_dir('doc_SA_sphinx_latex')
    iLock_CDP_doc_gen.sa2sphinx.main(
        DIR_PREFIX=OUT_DIR,
        exclude_instance_table_section=True,
        equation_format_ladder=False,
        exclude_test_cases=True,
        exclude_safety_requirements=True,
        attrformat=ATTR_FORMAT)  # print code comments along with equations