try:
    from simulators.base_simulator import SimulatorSpec, run_cli
except ModuleNotFoundError:
    from base_simulator import SimulatorSpec, run_cli

SPEC = SimulatorSpec("Transport", "TRANSPORT", ("BUS_DELAY", "ROUTE_DISRUPTION", "VEHICLE_BREAKDOWN"), ("city-bus-network", "transport-control-01"))

if __name__ == "__main__":
    run_cli(SPEC)
