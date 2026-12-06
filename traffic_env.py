import sumo_setup
from sumo_rl import SumoEnvironment

NET_FILE = "sumo_rl/nets/4x4-Lucas/4x4.net.xml"
ROUTE_FILE = "sumo_rl/nets/4x4-Lucas/4x4c1c2c1c2.rou.xml"


def make_env(out_csv_name=None, use_gui=False, num_seconds=3600, sumo_seed=42):

    return SumoEnvironment(
        net_file=NET_FILE,
        route_file=ROUTE_FILE,
        out_csv_name=out_csv_name,
        use_gui=use_gui,
        num_seconds=num_seconds,
        min_green=5,
        delta_time=5,
        sumo_seed=sumo_seed,
    )

