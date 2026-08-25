try:
    from simulators.base_simulator import SimulatorSpec, run_cli
except ModuleNotFoundError:
    from base_simulator import SimulatorSpec, run_cli

SPEC = SimulatorSpec("Citizen", "CITIZEN", ("ACCIDENT_REPORT", "FLOOD_REPORT", "POWER_COMPLAINT", "ROAD_DAMAGE_REPORT"), ("citizen-app", "city-helpline"))

if __name__ == "__main__":
    run_cli(SPEC)
