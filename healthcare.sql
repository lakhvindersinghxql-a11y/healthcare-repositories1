-- Healthcare operations project (SQLite). All data is synthetic sample data.
DROP TABLE IF EXISTS journey; DROP TABLE IF EXISTS appointments; DROP TABLE IF EXISTS vehicles;
DROP TABLE IF EXISTS deliveries; DROP TABLE IF EXISTS inventory; DROP TABLE IF EXISTS bom; DROP TABLE IF EXISTS kit_demand;

CREATE TABLE journey(patient_id INTEGER PRIMARY KEY, registration INT, triage INT, consultation INT, lab INT, pharmacy INT);
WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i+1 FROM n WHERE i<200)
INSERT INTO journey SELECT i, 5+(i*7)%16, 4+(i*11)%10, 10+(i*13)%18, 15+(i*17)%41, 6+(i*19)%20 FROM n;

CREATE TABLE appointments(id INTEGER PRIMARY KEY, doctor TEXT, day INT, slot INT, status TEXT);
WITH RECURSIVE n(i) AS (SELECT 0 UNION ALL SELECT i+1 FROM n WHERE i<319)
INSERT INTO appointments SELECT i+1,
 CASE i/80 WHEN 0 THEN 'Dr Rao' WHEN 1 THEN 'Dr Khan' WHEN 2 THEN 'Dr Sen' ELSE 'Dr Das' END,
 (i%80)/16+1, i%16+1,
 CASE WHEN (i*37+i/16)%11<2 THEN 'open' WHEN (i*29+i/7)%13<2 THEN 'noshow' ELSE 'attended' END FROM n;

CREATE TABLE vehicles(id TEXT PRIMARY KEY, capacity INT, cost_per_km REAL);
INSERT INTO vehicles VALUES ('VAN-1',60,14),('VAN-2',60,14),('TRUCK-1',100,22);

CREATE TABLE deliveries(id INTEGER PRIMARY KEY, x REAL, y REAL, demand INT);
WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i+1 FROM n WHERE i<24)
INSERT INTO deliveries SELECT i, (i*37)%41-20, (i*53)%43-21, 5+(i*7)%14 FROM n;

CREATE TABLE inventory(item TEXT PRIMARY KEY, stock INT, daily_use INT, lead_days INT, unit_cost REAL, order_cost REAL, holding_cost REAL, supplier TEXT);
INSERT INTO inventory VALUES
('Syringe',900,120,7,4,500,1,'MedSupply'),('Gloves',2500,260,5,3,400,0.8,'SafeCare'),
('IV set',150,40,10,35,600,6,'MedSupply'),('Saline',600,55,6,28,450,5,'PharmaOne'),
('Gauze',1200,90,4,6,300,1.5,'SafeCare'),('Test tube',200,75,8,7,350,1.2,'LabLine'),
('Catheter',300,12,12,48,550,9,'MedSupply');

CREATE TABLE bom(kit TEXT, item TEXT, qty INT);
INSERT INTO bom VALUES
('IV Kit','IV set',1),('IV Kit','Saline',2),('IV Kit','Gloves',2),('IV Kit','Syringe',1),
('Blood Test Kit','Syringe',1),('Blood Test Kit','Test tube',3),('Blood Test Kit','Gloves',2),('Blood Test Kit','Gauze',1),
('Catheter Kit','Catheter',1),('Catheter Kit','Gloves',4),('Catheter Kit','Gauze',3);

CREATE TABLE kit_demand(kit TEXT PRIMARY KEY, demand INT);
INSERT INTO kit_demand VALUES ('IV Kit',220),('Blood Test Kit',300),('Catheter Kit',80);
