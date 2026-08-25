try:
    from simulators.base_simulator import SimulatorSpec, run_cli
except ModuleNotFoundError:
    from base_simulator import SimulatorSpec, run_cli

SPEC = SimulatorSpec("Weather", "WEATHER", ("HEAVY_RAIN", "FLOOD_WARNING", "STORM_WARNING", "HIGH_TEMPERATURE"), ("weather-station-nagpur-01", "weather-station-airport-02"))

if __name__ == "__main__":
    run_cli(SPEC)
