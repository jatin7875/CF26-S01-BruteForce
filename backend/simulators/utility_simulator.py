try:
    from simulators.base_simulator import SimulatorSpec, run_cli
except ModuleNotFoundError:
    from base_simulator import SimulatorSpec, run_cli

SPEC = SimulatorSpec("Utility", "UTILITY", ("POWER_OUTAGE", "WATER_PIPE_FAILURE", "STREET_LIGHT_FAILURE"), ("electricity-grid-01", "water-network-02", "street-light-monitor"))

if __name__ == "__main__":
    run_cli(SPEC)
