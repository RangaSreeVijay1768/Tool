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

import V_and_V_report.pandoc_export.api as pandoc_export
from V_and_V_report.pandoc_export.options import (
    Options,
    LANG_SWE,
    LANG_ENG)


def _get_parameter(param, default):
    try:
        res = ParametersAPI.Get(param)
    except Exception:           # Wrapped .NET exception?
        res = None
    if res == None:
        res = default
    return res


def _get_file_contents(fname):
    output = None
    with open(fname, 'rb') as f:
        output = f.read()
    assert output is not None
    return output


def build_makefile(directory):
    filename = os.path.join(directory, "Makefile")
    with codecs.open(filename, "w", encoding="utf-8") as f:
        f.write(
"""
# Copyright (c) Prover Technology AB, 2023, all rights reserved.

# Top level Makefile for building a PDF/HTML document with
# prover-asciidoc templates

SHELL := bash
DOC := report
TEMPLATES := $(INTERNALTOOLS)/asciidoc-templates
PAGE_STYLE := twoside
PARA_STYLE := skip
#DRAFT := true

include $(TEMPLATES)/asciidoc.mk

.PHONY: all clean

all: $(DOC).pdf $(DOC).html

clean:
	rm -f $(DOC).{html,pdf,xml,tex} docinfo.html
	rm -rf _latexmk

# Additional dependencies for the build
report.xml: *.adoc
""")


def build_report_adoc(directory):
    filename = os.path.join(directory, "report.adoc")
    with codecs.open(filename, "w", encoding="utf-8") as f:
        ilock_version = Version.VersionString
        package_name = ProjectAPI.TopPackage
        package_abbreviation = package_name.upper()
        package_version = ProjectAPI.PackageVersion(package_name)
        project_name = ProjectAPI.Name
        project_abbreviation = ProjectAPI.Name[:3].upper()
        project_version = ProjectAPI.ProjectVersion
        doc_date = datetime.date.today().strftime("%Y-%m-%d")
        doc_ver = "1.0.draft"

        f.write(
"""
// Configurable parameters
:package-abbreviation: %s
:project: %s
:project-abbreviation: %s
:doc_date: %s
:doc_ver: %s
""" % (package_abbreviation, project_name, project_abbreviation, doc_date, doc_ver)
+
"""
// Fixed parameters
:doc_id: {package-abbreviation}-{project-abbreviation}-VR
:stem: asciimath
:sectnums:
:lang: en
:toclevels: 5
:status: DRAFT
:db2ltx_footer: {status}
:db2ltx_deflist: .sameline

= {project} verification report: Formal verification
noauthor
{doc_ver}, {doc_date}

== Introduction

This is the verification report for {project}.

//.Track layout for {project}.
//image::layout.png[Track layout]

== Versions

The following input files were used for the configuration:

...

The verification was performed using Prover iLock version %s, see
cite:[PiL:SUG]. The generic application is Prover iLock package %s version %s.
The configured project is project %s version %s with the following additional
configuration files and hashes:

...

== Deviations

This section contains descriptions of the issues encountered during formal verification.

include::report_deviations.adoc[]

<<<
:sectnums!:

[role="references"]
== References

bibliography::ref.bib[ieee]
""" % (ilock_version, package_name, package_version,
       project_name, project_version))


def build_report_docinfo(directory):
    filename = os.path.join(directory, "report-docinfo.xml")
    with codecs.open(filename, "w", encoding="utf-8") as f:
        f.write(
"""
<!-- revision history  -->
<revhistory>
  <revision>
    <revnumber>{doc_ver}</revnumber>
    <date>{doc_date}</date>
    <revremark>First version</revremark>
  </revision>
</revhistory>

<!-- document id -->
<biblioid>{doc_id}</biblioid>

<!-- organization -->
<orgname>Prover Technology</orgname>
""")


def build_report_bib(directory):
    filename = os.path.join(directory, "report.bib")
    with codecs.open(filename, "w", encoding="utf-8") as f:
        f.write(
"""
@techreport{PiL:SUG,
  title = {Prover iLock software user guide},
  institution = {Prover Technology},
  year = {2022},
  month = 08,
  day = 31,
  number = {ILOCK-SUG version 5.22}
}
""")

def main():
    """
    A script to generate a verification report
    directory containing the Asciidoc sources and Makefile.
    """
    output_directory = os.path.join(ProjectAPI.Location, "report")
    if not os.path.exists(output_directory):
        os.mkdir(output_directory)

    # Generate content
    # ----------------
    build_makefile(output_directory)
    build_report_adoc(output_directory)
    build_report_docinfo(output_directory)
    build_report_bib(output_directory)

    # Generate layout image
    layoutfile = os.path.join(output_directory, "layout.png")
    LayoutEditorAPI.DumpLayoutImage(layoutfile)

    # Deviations (from iLock verifier)
    opts = Options(
        filename="report_deviations.adoc",
        req_description=_get_parameter(
            "Informal_requirement_description", True),
        instantiated_req=_get_parameter(
            "Formal_requirement", False),
        response_fields=_get_parameter("Response_form", False),
        relevant_req_name_prefix=(""),
        merge_instances=_get_parameter("Merge_instances", True),
        list_valid=_get_parameter("List_valid", False),
        skip_deviation_no_description=True,
        language=LANG_ENG,
        skip_header=True,
        skip_deviation_headers=True,
        asciidoc=True)
    print("# Generating deviation report from verifier...")
    pandoc_export.generate(output_directory, opts)

    # DONE
    print("")
    print("The report can now be generated with this command line:")
    cyg_directory = output_directory.replace("C:\\", "/cygdrive/c/").replace("\\", "/")
    make_command = "make -C %s" % cyg_directory
    print("  " + make_command)

    print("")
    print("---------------------------------------------------------")
    print("Building report...")
    print("---------------------------------------------------------")
    import subprocess
    commands = (make_command)
    p = subprocess.Popen(commands, shell=True,
                         stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE)
    for l in p.stdout:
        print(l.strip())
    for l in p.stderr:
        print(l.strip())

main()