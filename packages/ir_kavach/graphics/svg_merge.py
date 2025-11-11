#!/usr/bin/env python
# Copyright (C) 2020 Prover Technology, all rights reserved

import argparse
import sys
import os

import xml.etree.ElementTree as ET
from xml.dom import minidom

# -------------------- helpers ----------------

def register_all_namespaces(filename):
    namespaces = dict([node for _, node in ET.iterparse(filename, events=['start-ns'])])
    for ns in namespaces:
        ET.register_namespace(ns, namespaces[ns])

# -------------------- main -------------------

def main():
    parser = argparse.ArgumentParser(
        description=(
            "Merges a number of SVG files. The merge consists of adding all <g> "
            "tags from all 'svg_file's and adding those to the 'base_svg_file'."
            "The page size is taken from the base_svg_file, the upper left "
            "corner of the relocated <g> layers will be aligned with the upper "
            "left corner of the base_svg_file."))
    parser.add_argument(
        'base_svg_file', type=argparse.FileType('r'),
        help="SVG files to merge'.")
    parser.add_argument(
        'svg_file', type=argparse.FileType('r'), nargs="+",
        help="SVG files to merge'.")
    parser.add_argument(
        '-o', '--out_file', type=argparse.FileType('w'),
        help="The target SVG file. Defaults to stdout.")
    args = parser.parse_args()

    # Out file
    if args.out_file:
        sys.stdout = args.out_file

    print("""<!--
This file has been created by merging svg files using command
    svg_merge.py %s %s
Do not modify this file! -->""" % (
    os.path.basename(args.base_svg_file.name),
    " ".join(os.path.basename(f.name) for f in args.svg_file)))

    # Take base file
    register_all_namespaces(args.base_svg_file)
    args.base_svg_file.seek(0)
    tree=ET.parse(args.base_svg_file)
    root=tree.getroot()

    # Add g-tags from other files
    for f in args.svg_file:
        register_all_namespaces(f)
        f.seek(0)
        svg = ET.parse(f)
        for g in svg.getroot():
            if g.tag == "{http://www.w3.org/2000/svg}g":
                root.append(g)

    # Print result
    #print(minidom.parseString(ET.tostring(root)).toprettyxml(indent="  "))
    print(minidom.parseString(ET.tostring(root)).toxml().replace('<?xml version="1.0" ?>', ''))


if __name__ == "__main__":
    main()
