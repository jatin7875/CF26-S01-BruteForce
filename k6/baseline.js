import { sendEvent, thresholds } from './common.js';
export const options = { vus: Number(__ENV.VUS || 10), duration: __ENV.DURATION || '30s', thresholds };
export default function () { sendEvent(); }
