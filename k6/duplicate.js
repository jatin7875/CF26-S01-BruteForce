import { cityEvent, sendEvent, thresholds } from './common.js';
const duplicate = cityEvent({ eventId: __ENV.EVENT_ID || 'EVT-K6-DUPLICATE-STORM', payload:{scenario:'citypulse-load-duplicate',expected:'one persisted event'} });
export const options = { vus:Number(__ENV.VUS || 20), duration:__ENV.DURATION || '20s', thresholds };
export default function () { sendEvent(duplicate); }
