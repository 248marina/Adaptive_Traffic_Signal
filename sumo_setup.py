import os

# SUMO-RL imports need SUMO_HOME before loading TraCI modules.
import sumo

if "SUMO_HOME" not in os.environ:
    os.environ["SUMO_HOME"] = sumo.SUMO_HOME
