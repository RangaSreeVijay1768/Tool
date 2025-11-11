#! /usr/bin/env python

from __future__ import absolute_import
from __future__ import print_function
from ..common import (
    get_main_program,
    get_tms_program,
    get_tms_link,
)


def get_mqtt_opcua_pairs(
        opc_inputs,
        opc_outputs,
        mqtt_name_fun,
        platform_name_fun=lambda v: v.Name):
    """
    Return pairs of "mqtt name" and "platform name" for the provided
    inputs and outputs.
    """
    # For inputs it is straightforward
    in_pairs = [(mqtt_name_fun(v), platform_name_fun(v)) for v in opc_inputs]

    # For outputs, the vital variables (occur when using "also_relays"
    # mode) need special treatment as the names are irregular
    vital_link = get_relay_stv_link()
    out_to_vital_ins = dict()
    for iop in vital_link.BackwardSignals:
        oname = iop.Sent.Variable.Name
        if oname not in out_to_vital_ins:
            out_to_vital_ins[oname] = list()
        out_to_vital_ins[oname].append(iop.Received.Variable)
    out_pairs = list()
    for v in opc_outputs:
        if v.Name in out_to_vital_ins:
            for invar in out_to_vital_ins[v.Name]:
                clip = invar.GetAttribute("ClipName")
                if clip:
                    topic = clip
                else:
                    topic = invar.Name
                out_pairs.append(("%s/%s" % (VITAL_LINK_NAME, topic),
                                  platform_name_fun(v)))
        else:
            out_pairs.append((mqtt_name_fun(v), platform_name_fun(v)))

    return in_pairs, out_pairs


def get_opcua_ios(prog, also_vital=False):
    """
    Returns two lists containing, respectively, the inputs and the outputs.

    param also_vital: Also include the vital i/os, that normally would
    be sent by wire. This is used when running the PLC against a simulation
    of the vital logic as well (in addition to a simulation of the TMS).
    """
    # Additional configuration files for OPC UA
    # Inputs
    opc_inputs = [i.Variable
                  for i in prog.Inputs
                  if is_man_var(i.Variable) or
                  also_vital and is_relay_var(i.Variable)]
    innames = set((i.Variable.Name for i in prog.Inputs))
    # Outputs
    opc_outputs = [i.Variable
                   for i in prog.Outputs
                   if is_man_var(i.Variable) or
                   also_vital and is_relay_var(i.Variable)]
    outnames = set((i.Variable.Name for i in prog.Outputs))

    # Stv <-> Stv i/os also travel via the Man panel
    li = get_stv_stv_link()
    for l in (li.ForwardSignals, li.BackwardSignals):
        for iop in l:
            if ((iop.Sent.Variable.Owner.Name == prog.Name and
                 iop.Sent.Variable.Name in outnames)):
                # Output
                opc_outputs.append(iop.Sent.Variable)
            elif ((iop.Received.Variable.Owner.Name == prog.Name and
                   iop.Received.Variable.Name in innames)):
                # Inputs
                opc_inputs.append(iop.Received.Variable)

    # Done
    return opc_inputs, opc_outputs


def mqtt_name_map(var):
    """
    Function mapping a variable to the name used in MQTT.
    """
    topic = var.Name
    if is_man_var(var):
        return "%s/%s" % (TMS_LINK_NAME, topic)
    elif is_relay_var(var):
        # Relay variables use a clip number as the MQTT topic name
        clip = var.GetAttribute("ClipName")
        if clip:
            topic = clip
        return "%s/%s" % (VITAL_LINK_NAME, topic)
    else:
        return "%s/%s" % (TMS_LINK_NAME, topic)


def export_mqtt_opcua_bridge_mapping(
        filename, inputs, outputs,
        input_namespace_prefix="2:Inputs",
        output_namespace_prefix="2:Outputs"):
    """
    Example from testing (on HIMax):

    Vreten_tms_link/640T_R_energized,2:MAN/2:man_640T_R_energized,OPCUA
    Vreten_tms_link/712_pushed,2:MAN/2:man_712_pushed,MQTT

    @param inputs: Pairs of (mqtt_name, platform_name) for input variables
    @param outputs: Pairs of (mqtt_name, platform_name) for output variables
    @param var_to_mqtt_callback: Function mapping variable to name
      used on MQTT broker
    """
    # Same as in MQTT config
    with open(filename, 'w') as f:
        f.write("# Inputs in PLC\n")
        for mqtt_name, platform_name in inputs:
            f.write("%s,%s/2:%s,MQTT\n" % (
                mqtt_name, input_namespace_prefix, platform_name))
        f.write("\n")
        f.write("# Outputs from PLC\n")
        for mqtt_name, platform_name in outputs:
            f.write("%s,%s/2:%s,OPCUA\n" % (
                mqtt_name, output_namespace_prefix, platform_name))

    print("")
    print(("MQTT-OPC UA mapping configuration exported to:\n  %s" % filename))
    print("  Use the mqtt_opcua_bridge to connect the MQTT broker "
          "to the OPC UA server.")