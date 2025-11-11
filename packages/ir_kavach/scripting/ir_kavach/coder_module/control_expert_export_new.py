#! /usr/bin/env python

from __future__ import absolute_import
from __future__ import print_function

import os
import shutil
import tempfile
import zipfile

import ProjectAPI

import xml.etree.ElementTree as ET
from control_expert.model.model import Model
from control_expert.hardware_atlas import load_atlas
from control_expert.converter.converter import XPG_CONVERTER
from control_expert.extractor.extractor_atlas import extract_atlas_from_zef
from control_expert.extractor.extractor_model import extract_model
from control_expert.utils.utils_misc import merge_lists
from lcf_utils.parse import try_parse_rjson
from iLock_IEC611_31.external_languages.ilock.importer import import_from_iLock_prog

# from .opcua_tools import (
#     get_opcua_ios,
#     get_mqtt_opcua_pairs,
#     mqtt_out_name_map,
#     mqtt_in_name_map,
#     export_mqtt_opcua_bridge_mapping,
# )

from ..common import (
    get_main_program,
)


def load_program_vars_from_rjson(file_path: str):
    rjson_variables = try_parse_rjson(file_path)
    inputs = sorted(
        set(
            merge_lists(
                [
                    [input[0] for input in io["inbound"]]
                    for io in rjson_variables["io"]
                    if "inbound" in io
                ]
            )
        )
    )

    outputs = sorted(
        set(
            merge_lists(
                [
                    [output[0] for output in io["outbound"]]
                    for io in rjson_variables["io"]
                    if "outbound" in io
                ]
            )
        )
    )

    return {"inputs": inputs, "outputs": outputs}


def control_expert_name_fun(var):
    name = var.Name
    if name[0].isdigit():
        name = "v" + name
    name = name.replace("-", "_")
    return name


def main():
    prog = get_main_program()
    if prog is None:
        return

    output_folder = os.path.join(
        ProjectAPI.Location, "control_expert")
    if not os.path.exists(output_folder):
        os.mkdir(output_folder)
    output_file_path = os.path.join(output_folder, "output.XPG")
    output_doc_path = os.path.join(output_folder, "doc.html")

    # Find set of physical i/os
    physical_inputs = list() # No physical i/os here
    physical_outputs = list() # No physical i/os here
    ins = 0
    outs = 0

    # Template ZEF project
    template = "innotrans"
    #template = "small"
    zef_file_path = os.path.join(
        ProjectAPI.PackageLocation(ProjectAPI.TopPackage),
        "control_expert",
        template + ".ZEF",
    )
    folder = tempfile.TemporaryDirectory()
    with zipfile.ZipFile(zef_file_path, "r") as zip_file:
        zip_file.extractall(folder.name)
    xef_file_path = os.path.join(folder.name, "unitpro.xef")
    with open(xef_file_path, "r", encoding="utf-8") as f:
        xef_xml = ET.fromstring(f.read())

    hardware_atlas = extract_atlas_from_zef(zef_file_path)
    hardware_atlas_disk = load_atlas(
        os.path.join(ProjectAPI.PackageLocation("control_expert"), "assets"))
    hardware_atlas.rack_atlas.update(hardware_atlas_disk.rack_atlas)
    hardware_atlas.module_atlas.update(hardware_atlas_disk.module_atlas)
    hardware_atlas.plc_atlas.update(hardware_atlas_disk.plc_atlas)
    hardware_atlas.drop_atlas.update(hardware_atlas_disk.drop_atlas)
    model : Model = extract_model(xef_xml, hardware_atlas)

    pou = import_from_iLock_prog(prog)
    diagram = import_diagram_from_plcprog(pou)
    model.logic_declaration.get_batch("SAFE").add_section(
        LadderDiagramSection(priority, diagram))

    xpg_xml = XPG_CONVERTER.render_model_to_xml(model, hardware_atlas)
    with open(output_file_path, "w+") as output_stream:
        result_str = ET.tostring(xpg_xml)
        output_stream.write(result_str)

    shutil.copy(zef_file_path, output_folder)

    # Get mqtt-opcua pairs
    # opc_inputs, opc_outputs = get_opcua_ios(prog, also_vital=True)
    # mqtt_opc_in, mqtt_opc_out = get_mqtt_opcua_pairs(
    #     opc_inputs,
    #     opc_outputs,
    #     mqtt_out_name_map,
    #     mqtt_in_name_map,
    #     control_expert_name_fun)
    # mapping_file = os.path.join(output_folder, "opcua_mapping.m580.csv")
    # print("\nGenerating configuration for the OPCUA MQTT bridge")
    # export_mqtt_opcua_bridge_mapping(
    #     mapping_file, mqtt_opc_in, mqtt_opc_out,
    #     input_namespace_prefix="2:DA/2:M580",
    #     output_namespace_prefix="2:DA/2:M580")

    os.startfile(output_folder)

    print("")
    print("The project logic has been exported to file in XPG format but")
    print("needs to be imported into a Control Expert project using the")
    print("tool Control Expert Classic.")
    print("  - Open the template ZEF file")
    print("  - Right-click on the 'Programs' icon in the tree and choose")
    print("    'Import' and select the generated XPG file")

main()