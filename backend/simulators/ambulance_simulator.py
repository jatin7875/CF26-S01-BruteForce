try:
    from simulators.base_simulator import SimulatorSpec, run_cli
except ModuleNotFoundError:
    from base_simulator import SimulatorSpec, run_cli

SPEC = SimulatorSpec("Ambulance", "EMERGENCY", ("AMBULANCE_REQUEST", "AMBULANCE_DISPATCHED", "AMBULANCE_ARRIVED"), ("ambulance-network", "ambulance-unit-17"))

if __name__ == "__main__":
    run_cli(SPEC)
