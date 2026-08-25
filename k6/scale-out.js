import { sendEvent, thresholds } from './common.js';
export const options = { vus:Number(__ENV.VUS || 100), duration:__ENV.DURATION || '45s', thresholds };
export default function () { sendEvent(); }
