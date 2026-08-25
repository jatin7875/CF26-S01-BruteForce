import { sendEvent, thresholds } from './common.js';
export const options = { scenarios: { moderate: { executor: 'constant-vus', vus: Number(__ENV.VUS || 50), duration: __ENV.DURATION || '60s' } }, thresholds };
export default function () { sendEvent(); }
