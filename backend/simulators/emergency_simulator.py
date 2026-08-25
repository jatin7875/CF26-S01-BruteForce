try:
    from simulators.base_simulator import SimulatorSpec, run_cli
except ModuleNotFoundError:
    from base_simulator import SimulatorSpec, run_cli

SPEC = SimulatorSpec("Emergency", "EMERGENCY", ("FIRE_ALERT", "MEDICAL_EMERGENCY", "POLICE_REQUEST"), ("emergency-control-01", "fire-dispatch-04", "police-control-02"))

if __name__ == "__main__":
    run_cli(SPEC)
