#!/usr/bin/env python
# Copyright (C) 2025 Prover Technology, all rights reserved

import argparse
from lxml import etree as ET

def delete_elements(tree, names_to_delete):
    root = tree.getroot()

    def recursive_filter(parent):
        for child in list(parent):
            id_attr = child.get('id', '')
            label_attr = child.get('{http://www.inkscape.org/namespaces/inkscape}label', '')
            if id_attr in names_to_delete or label_attr in names_to_delete:
                parent.remove(child)
            else:
                recursive_filter(child)

    recursive_filter(root)

def main():
    parser = argparse.ArgumentParser(description='Delete layers and objects by name from SVG.')
    parser.add_argument('input_svg', help='Input SVG file')
    parser.add_argument('output_svg', help='Output SVG file')
    parser.add_argument('name', nargs='+', help='Names of layers/objects to delete (ID or label)')

    args = parser.parse_args()

    parser = ET.XMLParser(remove_blank_text=True)
    tree = ET.parse(args.input_svg, parser)

    delete_elements(tree, set(args.name))

    tree.write(args.output_svg, pretty_print=True, encoding='utf-8', xml_declaration=True)

if __name__ == '__main__':
    main()
