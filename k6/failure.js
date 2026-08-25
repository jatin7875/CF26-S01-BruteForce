import http from 'k6/http';
import { cityEvent, sendEvent, thresholds } from './common.js';
export const options = { vus:Number(__ENV.VUS || 10), duration:__ENV.DURATION || '20s', thresholds };
export function setup(){
  const login=http.post(`${__ENV.API_URL}/auth/login`,JSON.stringify({username:__ENV.OPERATOR_USERNAME,password:__ENV.OPERATOR_PASSWORD}),{headers:{'Content-Type':'application/json'}});
  if(login.status!==200)throw new Error('operator login failed');
  const token=login.json('accessToken');
  const offline=http.patch(`${__ENV.API_URL}/services/POLICE-01/status`,JSON.stringify({status:'OFFLINE'}),{headers:{'Content-Type':'application/json',Authorization:`Bearer ${token}`}});
  if(offline.status!==200)throw new Error('police failure setup failed');
  return {token};
}
export default function(){sendEvent(cityEvent({eventType:'ROAD_ACCIDENT',severity:'HIGH',payload:{scenario:'citypulse-load-failure',expected:'police pending'}}));}
export function teardown(data){http.patch(`${__ENV.API_URL}/services/POLICE-01/status`,JSON.stringify({status:'ONLINE'}),{headers:{'Content-Type':'application/json',Authorization:`Bearer ${data.token}`}});}
