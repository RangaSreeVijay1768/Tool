# -*- coding: utf-8 mode:python -*-
import os
import sys
import clr
clr.AddReference("Prover-iLock-api")
from Prover.iLock.Scripting.Model.Report import POStatus
import VerificationReportAPI
import ProjectAPI


def name(r):
    if "-" in r:
        return '"%s"' % r
    return r


def main():
    vrep = VerificationReportAPI.GetReport()

    deviant_reqs = dict()
    for vr in vrep.Results:
        if ((not (vr.Status == POStatus.Valid) and
             (vr.Variant == "standard"))):
            #print vr.Requirement.Name, vr.Status, vr.Variant
            if vr.Requirement.Name not in deviant_reqs:
                deviant_reqs[vr.Requirement.Name] = set()
            deviant_reqs[vr.Requirement.Name].add(vr.Requirement.InstanceName)

    reqnames = sorted(set(r.Name for r in vrep.InstantiatedRequirements))

    verification_dir = os.path.join(ProjectAPI.Location, "verification")
    deviations_file = os.path.join(verification_dir, "deviations.dv")
    if os.path.exists(deviations_file):
        handle = sys.stdout
    else:
        if not os.path.exists(verification_dir):
            os.mkdir(verification_dir)
        handle = open(deviations_file, 'w')
        print("Writing draft deviations to deviations file...")

    handle.write("Mapping {\n")
    handle.write("\n")
    for r in reqnames:
        if r in deviant_reqs:
            handle.write("  %s  : %s;\n" % (name(r), name(r)) )
    handle.write("\n")
    handle.write("}\n")
    handle.write("\n")
    handle.write("Definitions {\n")
    handle.write("\n")
    handle.write('  """\n')
    handle.write('  *Description*:: Ignore this requirement temporarily to get a stable result on jenkins.\n')
    handle.write('  """\n')
    handle.write('  JenkinsIgnore :=\n')
    handle.write('    true;\n')

    for r in reqnames:
        if r in deviant_reqs:
            handle.write("\n")
            handle.write("  %s(obj) :=\n" % name(r))
            for inst in sorted(deviant_reqs[r]):
                handle.write('    """\n')
                handle.write('    *Description*:: Description, description, description.\n')
                handle.write('    """\n')
                handle.write('    | "%s" =>\n' % inst)
                handle.write('      false\n')
            handle.write("    | _ => false;\n")

    handle.write("\n")
    handle.write("}\n")
    handle.close()


main()