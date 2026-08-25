import { sendEvent, thresholds } from './common.js';
const smoke = __ENV.SMOKE === 'true';
export const options = { scenarios: { stress: { executor: 'ramping-vus', startVUs: 0, stages: smoke ? [{duration:'3s',target:2},{duration:'3s',target:5},{duration:'2s',target:0}] : [{duration:'30s',target:100},{duration:'45s',target:250},{duration:'45s',target:500},{duration:'60s',target:1000},{duration:'30s',target:0}], gracefulRampDown:'10s' } }, thresholds };
export default function () { sendEvent(); }
