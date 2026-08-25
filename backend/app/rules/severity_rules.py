SEVERITY_WEIGHTS = {
    "ROAD_ACCIDENT": 30,
    "CONGESTION_HIGH": 20,
    "HAZARDOUS_WEATHER": 15,
    "AMBULANCE_REQUEST": 25,
    "MULTIPLE_CITIZEN_REPORTS": 10,
    "CRITICAL_INFRASTRUCTURE_FAILURE": 30,
    "FIRE": 30,
}


def severity_level(score: int) -> str:
    if score <= 30:
        return "LOW"
    if score <= 60:
        return "MEDIUM"
    if score <= 80:
        return "HIGH"
    return "CRITICAL"
