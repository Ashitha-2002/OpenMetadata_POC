-- STAND-IN for the Databricks lakehouse so the POC can be tested without Databricks credentials.
-- The same two tables are loaded into real Databricks with airline/databricks/load_to_databricks.sql.
-- Run once:  docker exec -i airline_postgres psql -U airline_admin -d postgres -f - < 02_lakehouse_standin.sql
CREATE DATABASE lakehouse;
\connect lakehouse

CREATE SCHEMA ops_gold;

CREATE TABLE ops_gold.flights (
  flight_id            bigint PRIMARY KEY,
  flight_number        text,
  carrier_code         text,
  origin               text,
  destination          text,
  tail_number          text,
  scheduled_departure  timestamp,
  actual_departure     timestamp,
  scheduled_arrival    timestamp,
  actual_arrival       timestamp,
  status               text,
  departure_delay_min  int,
  arrival_delay_min    int
);
COMMENT ON TABLE ops_gold.flights IS 'One row per scheduled flight leg. The source of truth for on-time performance.';
COMMENT ON COLUMN ops_gold.flights.flight_id IS 'Unique id of one flight leg on one date.';
COMMENT ON COLUMN ops_gold.flights.carrier_code IS 'Two-letter airline code. Joins to ops.carriers in the PostgreSQL reference database.';
COMMENT ON COLUMN ops_gold.flights.origin IS 'IATA code of the departure airport. Joins to ops.airports.';
COMMENT ON COLUMN ops_gold.flights.destination IS 'IATA code of the arrival airport. Joins to ops.airports.';
COMMENT ON COLUMN ops_gold.flights.tail_number IS 'Registration of the aircraft that flew it. Joins to ops.aircraft.';
COMMENT ON COLUMN ops_gold.flights.status IS 'OPERATED or CANCELLED. Cancelled flights have no actual times or delays.';
COMMENT ON COLUMN ops_gold.flights.arrival_delay_min IS 'Actual minus scheduled arrival, in minutes. Negative means early. Used for on-time performance (on time = under 15).';
COMMENT ON COLUMN ops_gold.flights.departure_delay_min IS 'Actual minus scheduled departure, in minutes. Negative means early.';

CREATE TABLE ops_gold.delay_events (
  delay_id             bigint PRIMARY KEY,
  flight_id            bigint REFERENCES ops_gold.flights(flight_id),
  cause_code           text,
  departure_delay_min  int,
  arrival_delay_min    int
);
COMMENT ON TABLE ops_gold.delay_events IS 'One row for each flight that arrived 15 or more minutes late, with its single recorded cause.';
COMMENT ON COLUMN ops_gold.delay_events.cause_code IS 'Why the flight was late. Joins to ops.delay_cause_codes in the PostgreSQL reference database.';

\copy ops_gold.flights       FROM '/seed_dbx/flights.csv'       CSV HEADER
\copy ops_gold.delay_events  FROM '/seed_dbx/delay_events.csv'  CSV HEADER

GRANT CONNECT ON DATABASE lakehouse TO om_reader;
GRANT USAGE ON SCHEMA ops_gold TO om_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA ops_gold TO om_reader;
