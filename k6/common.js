import http from 'k6/http';
import { check } from 'k6';
import exec from 'k6/execution';

export const thresholds = {
  http_req_failed: ['rate<0.01'],
  http_req_duration: ['p(95)<500'],
  checks: ['rate>0.99'],
};

const locations = [
  { lat: 21.1034, lng: 79.0712, name: 'Wardha Road' },
  { lat: 21.1452, lng: 79.0882, name: 'Sitabuldi' },
  { lat: 21.0896, lng: 79.0705, name: 'Manish Nagar' },
];

export function cityEvent(overrides = {}) {
  const iteration = exec.scenario.iterationInTest;
  return {
    eventId: `EVT-K6-${Date.now()}-${__VU}-${iteration}`,
    eventType: 'CONGESTION_HIGH',
    category: 'TRAFFIC',
    source: 'k6-load-producer',
    eventTime: new Date().toISOString(),
    location: locations[iteration % locations.length],
    severity: 'MEDIUM',
    schemaVersion: 2,
    sequenceNumber: iteration,
    metadata: { runner: 'k6', scenario: exec.scenario.name },
    payload: { scenario: `citypulse-load-${exec.scenario.name}`, iteration },
    ...overrides,
  };
}

export function sendEvent(event = cityEvent()) {
  const response = http.post(`${__ENV.API_URL}/events`, JSON.stringify(event), {
    headers: { 'Content-Type': 'application/json', 'X-API-Key': __ENV.API_KEY },
    tags: { operation: 'event_ingestion' },
  });
  check(response, { 'event accepted by Kafka gateway': (item) => item.status === 202 });
  return response;
}
