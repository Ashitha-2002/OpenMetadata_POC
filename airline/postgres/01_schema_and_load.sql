-- Reference and maintenance data for the airline POC (all synthetic).
-- Runs once, automatically, the first time the container starts.
CREATE SCHEMA IF NOT EXISTS ops;

CREATE TABLE ops.carriers (
  carrier_code  text PRIMARY KEY,
  carrier_name  text NOT NULL
);
COMMENT ON TABLE ops.carriers IS 'Airlines that operate flights. Both are fictional.';

CREATE TABLE ops.airports (
  iata_code     text PRIMARY KEY,
  city          text NOT NULL,
  region        text,
  latitude      numeric(7,4),
  longitude     numeric(7,4),
  traffic_index numeric(4,2)
);
COMMENT ON TABLE ops.airports IS 'Airports served. iata_code is the public three-letter code.';
COMMENT ON COLUMN ops.airports.traffic_index IS 'Relative traffic volume, 1.00 = busiest airport in the network.';

CREATE TABLE ops.aircraft (
  tail_number  text PRIMARY KEY,
  carrier_code text NOT NULL REFERENCES ops.carriers(carrier_code),
  model        text NOT NULL,
  seats        int,
  year_built   int
);
COMMENT ON TABLE ops.aircraft IS 'Fleet register. tail_number identifies one physical aircraft.';

CREATE TABLE ops.delay_cause_codes (
  cause_code           text PRIMARY KEY,
  category             text NOT NULL,
  name                 text NOT NULL,
  description          text,
  carrier_controllable boolean
);
COMMENT ON TABLE ops.delay_cause_codes IS 'Why a flight was delayed. Each delay event points to exactly one code.';
COMMENT ON COLUMN ops.delay_cause_codes.carrier_controllable IS 'True when the airline itself could have prevented the delay.';

CREATE TABLE ops.maintenance_events (
  event_id             int PRIMARY KEY,
  tail_number          text NOT NULL REFERENCES ops.aircraft(tail_number),
  event_date           date NOT NULL,
  ata_chapter          text,
  fault_description    text,
  manual_ref           text,
  hours_out_of_service int
);
COMMENT ON TABLE ops.maintenance_events IS 'Unscheduled maintenance. manual_ref names the maintenance-manual section in the document library.';
COMMENT ON COLUMN ops.maintenance_events.manual_ref IS 'Maintenance manual section, e.g. MM-29-10. The document itself lives in Google Drive.';

\copy ops.carriers           FROM '/seed/carriers.csv'           CSV HEADER
\copy ops.airports           FROM '/seed/airports.csv'           CSV HEADER
\copy ops.aircraft           FROM '/seed/aircraft.csv'           CSV HEADER
\copy ops.delay_cause_codes  FROM '/seed/delay_cause_codes.csv'  CSV HEADER
\copy ops.maintenance_events FROM '/seed/maintenance_events.csv' CSV HEADER

-- A read-only login for OpenMetadata (least privilege: it only needs to read metadata and rows).
CREATE ROLE om_reader LOGIN PASSWORD 'om_reader_pw';
GRANT CONNECT ON DATABASE airline TO om_reader;
GRANT USAGE ON SCHEMA ops TO om_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA ops TO om_reader;
