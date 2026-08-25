import sys
import logging

try:
    from simulators.base_simulator import SimulatorSpec, run_cli
    from app.config import settings
except ModuleNotFoundError:
    from base_simulator import SimulatorSpec, run_cli
    import sys
    import os
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
    from app.config import settings

SPEC = SimulatorSpec("Traffic", "TRAFFIC", ("CONGESTION", "CONGESTION_90_PERCENT", "ROAD_ACCIDENT", "ROAD_BLOCKED", "TRAFFIC_SIGNAL_FAILURE"), ("traffic-camera-23", "traffic-sensor-11", "junction-monitor-07"))

if __name__ == "__main__":
    if settings.enable_real_traffic and settings.traffic_api_key:
        logging.warning("REAL TRAFFIC IS ENABLED (ENABLE_REAL_TRAFFIC=true) and TomTom API key is configured.")
        logging.warning("Disabling the normal random traffic simulator by default to avoid duplicate data.")
        sys.exit(0)
    run_cli(SPEC)
