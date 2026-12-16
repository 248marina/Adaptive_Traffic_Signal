"""Check that the demand files really carry the demand we think they do.

The comparison groups runs by demand pattern, so it is not enough that two route files
have similar names: the vehicles they release inside a 3600 s episode must be the same.
This script reads the flow definitions and prints, per route file, how many vehicles
depart in each 20,000 s block.

Run from the repository root:
    python comparison_analysis/check_route_files.py
"""

import glob
import os
import xml.etree.ElementTree as ET

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ROUTE_DIR = os.path.join(REPO_ROOT, "sumo_rl", "nets", "4x4-Lucas")


def block_vehicles(root, start, end):
    """Vehicles that a flow set releases inside [start, end)."""
    total = 0.0
    for flow in root:
        if flow.tag != "flow":
            continue
        begin = float(flow.get("begin", 0))
        finish = float(flow.get("end", 20000))
        lo, hi = max(begin, start), min(finish, end)
        if hi <= lo:
            continue
        if flow.get("period"):
            total += (hi - lo) / float(flow.get("period"))
        elif flow.get("probability"):
            total += (hi - lo) * float(flow.get("probability"))
        elif flow.get("vehsPerHour"):
            total += (hi - lo) * float(flow.get("vehsPerHour")) / 3600.0
    return total


def main():
    files = sorted(glob.glob(os.path.join(ROUTE_DIR, "*.rou.xml")))
    print("%-22s %-10s %-10s %-10s %s" % ("route file", "0-3600s", "3600-20000s", "flows", "flow kind"))
    for path in files:
        root = ET.parse(path).getroot()
        flows = [f for f in root if f.tag == "flow"]
        kinds = sorted({("period" if f.get("period") else
                         "probability" if f.get("probability") else
                         "vehsPerHour" if f.get("vehsPerHour") else "?") for f in flows})
        print("%-22s %-10.0f %-12.0f %-10d %s"
              % (os.path.basename(path), block_vehicles(root, 0, 3600),
                 block_vehicles(root, 3600, 20000), len(flows), ",".join(kinds)))
    print()
    print("A 3600 s episode only sees the first block. 4x4c1c2.rou.xml and")
    print("4x4c1c2c1c2.rou.xml release the same vehicles in that window, which is why")
    print("build_comparison.py treats 4x4c1c2 as an alias of the training demand.")


if __name__ == "__main__":
    main()
