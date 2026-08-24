import type { CityEvent, CityService, Incident, LoadPoint, ProvenanceStep } from "../types";

const locs = { wardha:{lat:21.1034,lng:79.0712,name:"Wardha Road"}, manish:{lat:21.0896,lng:79.0705,name:"Manish Nagar"}, civil:{lat:21.1547,lng:79.0747,name:"Civil Lines"}, dhar:{lat:21.1394,lng:79.0552,name:"Dharampeth"}, sita:{lat:21.1452,lng:79.0882,name:"Sitabuldi"}, airport:{lat:21.0922,lng:79.0472,name:"Airport Road"} };
const e=(id:string,type:string,category:CityEvent["category"],source:string,time:string,location:CityEvent["location"],severity:CityEvent["severity"],incident?:string,payload:Record<string,unknown>={}):CityEvent=>({eventId:id,eventType:type,category,source,eventTime:`2026-08-24T${time}+05:30`,receivedAt:`2026-08-24T${time.slice(0,6)}${String(Number(time.slice(6,8))+2).padStart(2,'0')}+05:30`,location,severity,schemaVersion:1,correlationId:incident,status:"PROCESSED",payload});
export const events:CityEvent[]=[
 e("EVT-2026-10482","AMBULANCE_REQUEST","EMERGENCY","emergency-dispatch-04","18:36:02",locs.wardha,"CRITICAL","INC-401",{unit:"AMB-17",priority:"P1"}),
 e("EVT-2026-10481","CITIZEN_ACCIDENT_REPORT","CITIZEN","citizen-app","18:35:11",locs.wardha,"HIGH","INC-401",{reports:4}),
 e("EVT-2026-10480","ROAD_ACCIDENT","TRAFFIC","traffic-camera-23","18:34:06",locs.wardha,"HIGH","INC-401",{vehicleCount:3,confidence:.96}),
 e("EVT-2026-10479","CONGESTION_90_PERCENT","TRAFFIC","traffic-sensor-WR11","18:32:17",locs.wardha,"MEDIUM","INC-401",{occupancy:90}),
 e("EVT-2026-10478","HEAVY_RAIN","WEATHER","weather-station-08","18:30:02",locs.wardha,"MEDIUM","INC-401",{rainfallMm:38}),
 e("EVT-2026-10477","WATER_LEVEL_RISING","WEATHER","flood-sensor-MN3","18:28:44",locs.manish,"HIGH","INC-398",{levelCm:84}),
 e("EVT-2026-10476","FEEDER_TRIP","UTILITY","grid-monitor-DH7","18:27:18",locs.dhar,"MEDIUM","INC-392",{feeder:"DHR-07"}),
 e("EVT-2026-10475","BUS_ROUTE_DELAY","TRANSPORT","transit-control","18:25:09",locs.sita,"MEDIUM","INC-389",{routes:[3,17,42]}),
 e("EVT-2026-10474","PIPE_PRESSURE_DROP","UTILITY","water-grid-CL2","18:22:51",locs.civil,"HIGH","INC-382",{pressureBar:1.1}),
 e("EVT-2026-10473","SLOW_TRAFFIC","TRAFFIC","traffic-sensor-AR8","18:20:34",locs.airport,"LOW","INC-377",{speedKph:19}),
];
const timeline=events.slice(0,5).reverse().map(x=>({time:x.eventTime,category:x.category,title:x.eventType.replaceAll('_',' '),source:x.source,severity:x.severity,eventId:x.eventId}));
export const incidents:Incident[]=[
 {incidentId:"INC-401",title:"Major Road Accident",severityScore:94,severityLevel:"CRITICAL",status:"ACTIVE",location:locs.wardha,eventCount:5,firstEventTime:"2026-08-24T18:30:02+05:30",lastEventTime:"2026-08-24T18:36:02+05:30",targetServices:["Police","Ambulance","Traffic Control","Public Transport","Citizen Alerts"],deliveries:[{service:"Police",status:"DELIVERED"},{service:"Ambulance",status:"DELIVERED"},{service:"Traffic Control",status:"DELIVERED"},{service:"Public Transport",status:"PENDING"},{service:"Citizen Alerts",status:"DELIVERED"}],timeline},
 {incidentId:"INC-398",title:"Urban Flooding",severityScore:78,severityLevel:"HIGH",status:"ACTIVE",location:locs.manish,eventCount:8,firstEventTime:"2026-08-24T18:18:02+05:30",lastEventTime:"2026-08-24T18:28:44+05:30",targetServices:["Disaster Management","Traffic Control","Public Transport","Citizen Alerts"],deliveries:[],timeline:[]},
 {incidentId:"INC-392",title:"Power Outage",severityScore:52,severityLevel:"MEDIUM",status:"MONITORING",location:locs.dhar,eventCount:3,firstEventTime:"2026-08-24T18:14:02+05:30",lastEventTime:"2026-08-24T18:27:18+05:30",targetServices:["Electricity Department","Municipal Control"],deliveries:[],timeline:[]},
 {incidentId:"INC-389",title:"Bus Network Disruption",severityScore:46,severityLevel:"MEDIUM",status:"ACTIVE",location:locs.sita,eventCount:6,firstEventTime:"2026-08-24T18:10:02+05:30",lastEventTime:"2026-08-24T18:25:09+05:30",targetServices:["Public Transport","Citizen Alerts"],deliveries:[],timeline:[]},
 {incidentId:"INC-382",title:"Water Pipeline Failure",severityScore:67,severityLevel:"HIGH",status:"ACTIVE",location:locs.civil,eventCount:4,firstEventTime:"2026-08-24T17:58:02+05:30",lastEventTime:"2026-08-24T18:22:51+05:30",targetServices:["Water Department","Municipal Control","Citizen Alerts"],deliveries:[],timeline:[]},
 {incidentId:"INC-377",title:"Traffic Congestion",severityScore:28,severityLevel:"LOW",status:"RESOLVED",location:locs.airport,eventCount:7,firstEventTime:"2026-08-24T17:44:02+05:30",lastEventTime:"2026-08-24T18:20:34+05:30",targetServices:["Traffic Control"],deliveries:[],timeline:[]}
];
export const services:CityService[]=["Police Service","Ambulance Service","Traffic Control","Public Transport","Citizen Alerts","Weather Service","Electricity Department","Water Department","Disaster Management","Municipal Control","Fire Service","Airport Operations"].map((name,i)=>({serviceId:`SVC-${String(i+1).padStart(2,'0')}`,name,status:i===3?"OFFLINE":"ONLINE",consumerLag:i===3?null:(i*3)%11,delivered:1839-i*73,pending:i===3?14:i%4,failed:i%3,lastSeen:i===3?"8 min ago":`${(i%5)+1} sec ago`}));
export const provenance:ProvenanceStep[]=[
 {component:"Traffic Camera 23",action:"Event generated",time:"18:34:06.000",duration:"—",status:"SUCCESS",detail:"Camera analytics confidence 96%"},
 {component:"FastAPI Gateway",action:"Request accepted",time:"18:34:06.412",duration:"7 ms",status:"SUCCESS",detail:"Producer key validated"},
 {component:"Schema Validator",action:"Schema v1 validated",time:"18:34:06.419",duration:"2 ms",status:"SUCCESS",detail:"Required event envelope fields present"},
 {component:"Event Fabric",action:"Published to city.events",time:"18:34:06.421",duration:"5 ms",status:"SUCCESS",detail:"Partition 3 · offset 2,048,821"},
 {component:"Deduplication",action:"Unique event confirmed",time:"18:34:06.429",duration:"3 ms",status:"SUCCESS",detail:"eventId not previously observed"},
 {component:"Correlation Engine",action:"Matched INC-401",time:"18:34:06.436",duration:"12 ms",status:"SUCCESS",detail:"Within 0.3 km and 10-minute window"},
 {component:"Severity Engine",action:"Score recalculated to 65",time:"18:34:06.448",duration:"4 ms",status:"SUCCESS",detail:"Road accident contributor +30"},
 {component:"Routing Engine",action:"Five targets selected",time:"18:34:06.452",duration:"8 ms",status:"SUCCESS",detail:"Police, ambulance, traffic, transit, alerts"}
];
export const activity=Array.from({length:30},(_,i)=>({time:`${17+Math.floor((45+i)/60)}:${String((45+i)%60).padStart(2,'0')}`,all:440+((i*47)%290),traffic:180+((i*31)%140),emergency:35+((i*17)%70),weather:42+((i*13)%50)}));
export const loadPoints:LoadPoint[]=Array.from({length:24},(_,i)=>({time:`${i*5}s`,requests:120+Math.round(i*49+Math.sin(i)*80),latency:34+Math.round(i*2.1+Math.sin(i/2)*12),processed:110+Math.round(i*46),lag:5+Math.round(Math.max(0,i-10)*2.2),errors:Number((.03+i*.007).toFixed(2))}));
