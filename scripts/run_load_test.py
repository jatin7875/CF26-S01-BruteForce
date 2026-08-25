"""Run an official k6 profile and import its measured summary into CityPulse."""

import argparse
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from datetime import UTC, datetime
from pathlib import Path

import httpx
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
K6_DIR = ROOT / "k6"
load_dotenv(BACKEND / ".env")


def metric(summary: dict, name: str, value: str, default: float = 0) -> float:
    return float(summary.get("metrics", {}).get(name, {}).get("values", {}).get(value, default) or default)


def main() -> int:
    parser = argparse.ArgumentParser(description="Execute and persist a CityPulse k6 load test")
    parser.add_argument("--scenario", choices=("baseline", "moderate", "stress", "spike", "duplicate", "scale-out", "failure"), required=True)
    parser.add_argument("--consumers", type=int, default=1, help="Total processor consumers, including the embedded API consumer")
    parser.add_argument("--vus", type=int)
    parser.add_argument("--duration")
    parser.add_argument("--smoke", action="store_true", help="Use the short stress profile for safe local verification")
    parser.add_argument("--api-url", default=os.getenv("CITYPULSE_API_URL", "http://localhost:8000/api"))
    parser.add_argument("--admin-username", default=os.getenv("CITYPULSE_ADMIN_USERNAME", "admin"))
    parser.add_argument("--admin-password", default=os.getenv("CITYPULSE_ADMIN_PASSWORD"))
    parser.add_argument("--operator-username", default=os.getenv("CITYPULSE_OPERATOR_USERNAME", "operator"))
    parser.add_argument("--operator-password", default=os.getenv("CITYPULSE_OPERATOR_PASSWORD"))
    args = parser.parse_args()
    api_key = os.getenv("SIMULATOR_API_KEY")
    if not api_key or not args.admin_password:
        parser.error("SIMULATOR_API_KEY and CITYPULSE_ADMIN_PASSWORD are required")
    if args.scenario == "failure" and not args.operator_password:
        parser.error("CITYPULSE_OPERATOR_PASSWORD is required for the failure scenario")
    if args.consumers < 1:
        parser.error("--consumers must be at least 1")

    client = httpx.Client(timeout=15)
    login = client.post(f"{args.api_url}/auth/login", json={"username": args.admin_username, "password": args.admin_password})
    login.raise_for_status()
    headers = {"Authorization": f"Bearer {login.json()['accessToken']}"}
    before = client.get(f"{args.api_url}/metrics", headers=headers).json()

    extra_consumers: list[subprocess.Popen] = []
    creation_flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    for _ in range(max(0, args.consumers - 1)):
        extra_consumers.append(subprocess.Popen([sys.executable, "-m", "app.kafka.consumer"], cwd=BACKEND, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=creation_flags))
    if extra_consumers:
        time.sleep(3)

    result_dir = ROOT / "outputs" / "load-tests" / f"{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}-{args.scenario}"
    result_dir.mkdir(parents=True, exist_ok=True)
    summary_path = result_dir / "summary.json"
    env = os.environ.copy()
    env.update({
        "API_URL": args.api_url,
        "API_KEY": api_key,
        "OPERATOR_USERNAME": args.operator_username,
        "OPERATOR_PASSWORD": args.operator_password or "",
        "SMOKE": "true" if args.smoke else "false",
        "EVENT_ID": f"EVT-K6-DUP-{int(time.time())}",
    })
    if args.vus: env["VUS"] = str(args.vus)
    if args.duration: env["DURATION"] = args.duration

    k6 = shutil.which("k6")
    if k6:
        command = [k6, "run", f"--summary-export={summary_path}", str(K6_DIR / f"{args.scenario}.js")]
    elif shutil.which("docker"):
        docker_api_url = args.api_url.replace("localhost", "host.docker.internal").replace("127.0.0.1", "host.docker.internal")
        env["API_URL"] = docker_api_url
        command = ["docker", "run", "--rm", "-e", "API_URL", "-e", "API_KEY", "-e", "OPERATOR_USERNAME", "-e", "OPERATOR_PASSWORD", "-e", "SMOKE", "-e", "EVENT_ID", "-e", "VUS", "-e", "DURATION", "-v", f"{K6_DIR.resolve()}:/scripts:ro", "-v", f"{result_dir.resolve()}:/results", "grafana/k6:latest", "run", "--summary-export=/results/summary.json", f"/scripts/{args.scenario}.js"]
    else:
        parser.error("Install k6 or Docker to execute load profiles")

    samples: list[dict] = []
    stopped = threading.Event()
    started_monotonic = time.monotonic()

    def monitor() -> None:
        monitor_client = httpx.Client(timeout=5)
        while not stopped.wait(1):
            try:
                current = monitor_client.get(f"{args.api_url}/metrics", headers=headers).json()
                samples.append({"time": f"{int(time.monotonic()-started_monotonic)}s", "requests": current["ingestion"]["incomingPerSecond"], "latency": current["processing"]["p95LatencyMs"], "processed": current["processing"]["processedPerSecond"], "lag": current["kafka"]["consumerLag"], "errors": current["ingestion"]["rejectedTotal"] - before["ingestion"]["rejectedTotal"]})
            except Exception:
                pass
        monitor_client.close()

    monitor_thread = threading.Thread(target=monitor, daemon=True)
    monitor_thread.start()
    started_at = datetime.now(UTC)
    print(f"Running {args.scenario} with {args.consumers} consumer(s); secrets are passed through environment variables.")
    try:
        completed = subprocess.run(command, cwd=ROOT, env=env, check=False)
        for _ in range(10):
            snapshot = client.get(f"{args.api_url}/metrics", headers=headers).json()
            if snapshot["kafka"]["consumerLag"] == 0:
                break
            time.sleep(1)
        completed_at = datetime.now(UTC)
        after = client.get(f"{args.api_url}/metrics", headers=headers).json()
        summary = json.loads(summary_path.read_text(encoding="utf-8")) if summary_path.exists() else {}
        elapsed = max((completed_at - started_at).total_seconds(), 0.001)
        http_reqs = metric(summary, "http_reqs", "count")
        payload = {
            "status": "COMPLETED" if completed.returncode == 0 else "FAILED",
            "scenario": args.scenario.replace("-", "_").upper(),
            "virtualUsers": int(metric(summary, "vus_max", "max", args.vus or 1)),
            "consumerCount": after["kafka"]["activeConsumers"],
            "durationSeconds": elapsed,
            "requestsPerSecond": metric(summary, "http_reqs", "rate", http_reqs / elapsed),
            "averageLatencyMs": metric(summary, "http_req_duration", "avg"),
            "p95LatencyMs": metric(summary, "http_req_duration", "p(95)"),
            "errorRate": metric(summary, "http_req_failed", "rate"),
            "processedPerSecond": max(0, after["processing"]["processedTotal"] - before["processing"]["processedTotal"]) / elapsed,
            "consumerLag": after["kafka"]["consumerLag"],
            "duplicateCount": max(0, after["processing"]["duplicatesTotal"] - before["processing"]["duplicatesTotal"]),
            "startedAt": started_at.isoformat(),
            "completedAt": completed_at.isoformat(),
            "samples": samples,
            "notes": f"k6 exit={completed.returncode}; thresholds are authoritative; consumer count measured from Kafka group membership",
        }
        imported = client.post(f"{args.api_url}/load-tests/import", headers=headers, json=payload)
        imported.raise_for_status()
        result = imported.json()
        print(f"Stored {result['runId']} status={result['status']} req/s={result['requestsPerSecond']:.2f} p95={result['p95LatencyMs']:.2f}ms")
        return completed.returncode
    finally:
        stopped.set(); monitor_thread.join(timeout=2); client.close()
        for process in extra_consumers:
            process.terminate()
        for process in extra_consumers:
            try: process.wait(timeout=5)
            except subprocess.TimeoutExpired: process.kill()


if __name__ == "__main__":
    raise SystemExit(main())
