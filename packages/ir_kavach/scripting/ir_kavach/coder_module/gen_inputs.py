#!/usr/bin/env python
# {copyright_header}

"""
Prover iLock HMI module helper script

The script reads the variable map of an interlocking and generates
MQTT configuration files to be used with the HMI module.
"""

import json
import os.path


def line_gen(filename):
    lines = []
    with open(filename) as f:
        for line in f:
            stripped = line.strip()
            if stripped:
                lines.append(stripped)
    return lines


def main(filename, program_name):
    if os.path.exists(filename):
        mode = None
        hmi_outputs = []
        wayside_outputs = []
        ixl_outputs = []
        ixl_inputs = []
        for line in line_gen(filename):
            if line == "# Inputs":
                mode = "inputs"
            elif line == "# Outputs":
                mode = "outputs"
            elif line.startswith("#"):
                mode = None
            else:
                number, name = line.split("=")
                if mode == "inputs":
                    ixl_inputs.append(name)
                    if name.endswith("HMI"):
                        hmi_outputs.append(name)
                    else:
                        wayside_outputs.append(name)
                elif mode == "outputs":
                    ixl_outputs.append(name)

        ixl_outputs_json = [[name, None] for name in ixl_outputs]

        dir_name = os.path.dirname(filename)
        with open(os.path.join(dir_name, 'hmi.json'), 'w') as f:
            hmi_outputs_json = [[name, None] for name in hmi_outputs]
            out = {
                "io": [{
                    "program": program_name,
                    "outbound": hmi_outputs_json,
                    "inbound": ixl_outputs_json
                }]
            }
            f.write(json.dumps(out, indent=4))

        with open(os.path.join(dir_name, 'wayside.json'), 'w') as f:
            wayside_outputs_json = [[name, None] for name in wayside_outputs]
            out = {
                "io": [{
                    "program": program_name,
                    "outbound": wayside_outputs_json,
                    "inbound": ixl_outputs_json
                }]
            }
            f.write(json.dumps(out, indent=4))

        with open(os.path.join(dir_name, 'interlocking.json'), 'w') as f:
            ixl_inputs_json = [[name, None] for name in ixl_inputs]
            out = {
                "io": [{
                    "program": program_name,
                    "outbound": ixl_outputs_json,
                    "inbound": ixl_inputs_json
                }]
            }
            f.write(json.dumps(out, indent=4))

if __name__ == '__main__':
    main()