export const headings=['Households and schools','Morning peak','Power and outages','Food, water and drainage','Proposed regional agreement'];
export const titles={overview:'Overview',transport:'Daily travel',power:'Hourly power',living:'Living costs & space',water:'River & water',trade:'Neighbors',cases:'City cases'};
export const scenariosEN={base:'Phase one',growth:'More residents',storm:'Storm & closures',exchange:'Mutual aid',rush:'More through traffic',calm:'Low wind & sun',storage:'Shared battery',hospital:'Hospital reserve',shift:'Pre-cooling',trade:'Trial agreement',safe:'Split storage',custom:'Custom'};
export const phaseFields={
  D:'Residents per detached home',R:'Residents per townhouse',A:'Residents per apartment',floors:'Low-rise floors',
  net:'Usable low-rise area (%)',flat:'Usable apartment area (%)',goal:'Area goal (m² per person)',
  workers:'Workers (%)',pupils:'Students (%)',seats1:'S1 primary places',seats2:'S2 middle school places',seats3:'S3 high school places',
  closed:'Road bridges',traffic:'Peak direction through traffic (cars/h per bridge)',green:'Effective green time (%)',through:'Through share at exit (%)',
  walkSpeed:'Walking speed (km/h)',carBias:'Car preference factor',busSeats:'Places per bus',U1:'U1 headway (min)',U2:'U2 headway (min)',U3:'U3 headway (min)',
  schoolWave:'Arrivals in busiest 15 min (%)',dwell:'Drop-off time (s)',fixed:'Base kW per home at 19:00',personLoad:'Extra kW per resident at 19:00',
  business:'Non-residential kW at 19:00',nuclear:'E3 local share (kW)',gas:'E4 maximum output (kW)',wind:'Average turbine output (%)',
  cover:'Solar panel land coverage (%)',sun:'Sunlight multiplier (%)',g1:'G1 throughput (kW)',move:'Shift from each of 18:00 and 19:00 (kW)',
  battery:'Usable storage (kWh)',batteryRate:'Inverter power (kW)',protect:'Hospital share (%)',critical:'Critical hospital load (kW)',fault:'Outage from 18:00 to 22:00',
  dry:'Dry food (kg/person/day)',fresh:'Fresh food (kg/person/day)',grainStock:'Dry food stock (t)',coldStock:'Fresh food stock (t)',stockFloor:'Dry food reserve (days)',
  delivery:'Regular deliveries disrupted (%)',roadDays:'Days of disruption',water:'Water (L/person/day)',safeWater:'Emergency clean water (m³)',
  waterPlant:'Water supply (m³/day)',sewage:'Sewage treatment (m³/day)',rain:'Rain per storm (mm)',deal:'Test a trial agreement',
  tie:'Two-way line limit (kW)',neighborTake:'Neighbors can accept (kW)',neighborSupply:'Neighbors can supply (kW)',backupFood:'Alternative deliveries (t/day)'
};
export const options={open:'Both open',T2:'North shut',T5:'South shut',none:'Normal',grid:'G1 offline',nuclear:'E3 offline'};
