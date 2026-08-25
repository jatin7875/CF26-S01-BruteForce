import { sendEvent, thresholds } from './common.js';
const peak = Number(__ENV.VUS || 500);
export const options = { scenarios: { spike: { executor:'ramping-vus', startVUs:1, stages:[{duration:__ENV.RAMP || '5s',target:peak},{duration:__ENV.HOLD || '20s',target:peak},{duration:'5s',target:1}] } }, thresholds };
export default function () { sendEvent(); }
