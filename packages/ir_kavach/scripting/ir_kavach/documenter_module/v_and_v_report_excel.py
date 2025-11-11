#! /usr/bin/env python2
# -*- coding: utf-8 mode:python -*-
# CODE: Python
# FILE: gen_v_report.py  [copied from sl_tb, WIP]
# Copyright (C) 2015-2021 Prover Technology, All Rights Reserved

import datetime
import codecs
import os
import shutil
import re

import CodeAPI
import Version
import PiExpressionFactory as xpf
import UtilityAPI
import LayoutEditorAPI
import ProjectAPI
try:
    import ParametersAPI
except ImportError:
    pass

from V_and_V_report import Excel_Export as ExcelExport

def main():
    """
    A script to generate an verification report in Excel foramt.
    """
    output_directory = os.path.join(ProjectAPI.Location, "report")
    if not os.path.exists(output_directory):
        os.mkdir(output_directory)
    filename = os.path.join(output_directory, "VerificationReport.xls")

    ExcelExport.main(filename=filename,
                     export_csv=False,
                     include_verification=True,
                     include_simulation=True)


main()