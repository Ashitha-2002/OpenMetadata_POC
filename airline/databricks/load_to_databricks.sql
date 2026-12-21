-- Fixed after a first run failed with DELTA_FAILED_TO_MERGE_FIELDS (see the COPY INTO notes below). The fixed version has not yet been confirmed in a workspace.
-- Loads the two fact tables of the airline POC into Databricks. Run in a SQL warehouse / notebook.
--
-- 0. Pick a catalog you may write to. If you cannot create a catalog, replace `airline` below with
--    an existing one (for example the catalog you already connected to OpenMetadata).
CREATE CATALOG IF NOT EXISTS airline;
CREATE SCHEMA  IF NOT EXISTS airline.ops_gold COMMENT 'Gold-layer airline operations tables (synthetic POC data).';
CREATE VOLUME  IF NOT EXISTS airline.ops_gold.landing;

-- 1. Upload flights.csv and delay_events.csv (from poc/airline/out/databricks/) into the volume:
--    Catalog Explorer -> airline -> ops_gold -> landing -> Upload to this volume.

-- 2. Create the tables with explicit types (the CSV has a header row).
CREATE OR REPLACE TABLE airline.ops_gold.flights (
  flight_id            BIGINT    COMMENT 'Unique id of one flight leg on one date.',
  flight_number        STRING,
  carrier_code         STRING    COMMENT 'Two-letter airline code. Joins to ops.carriers in the PostgreSQL reference database.',
  origin               STRING    COMMENT 'IATA code of the departure airport. Joins to ops.airports.',
  destination          STRING    COMMENT 'IATA code of the arrival airport. Joins to ops.airports.',
  tail_number          STRING    COMMENT 'Registration of the aircraft that flew it. Joins to ops.aircraft.',
  scheduled_departure  TIMESTAMP,
  actual_departure     TIMESTAMP,
  scheduled_arrival    TIMESTAMP,
  actual_arrival       TIMESTAMP,
  status               STRING    COMMENT 'OPERATED or CANCELLED. Cancelled flights have no actual times or delays.',
  departure_delay_min  INT       COMMENT 'Actual minus scheduled departure, in minutes. Negative means early.',
  arrival_delay_min    INT       COMMENT 'Actual minus scheduled arrival, in minutes. Negative means early. On time means under 15.'
) COMMENT 'One row per scheduled flight leg. The source of truth for on-time performance.';

-- CSV columns arrive as text. Cast each one explicitly: a plain COPY INTO fails with
-- DELTA_FAILED_TO_MERGE_FIELDS. TRY_CAST returns NULL (not an error) for the empty
-- times and delays of cancelled flights.
COPY INTO airline.ops_gold.flights
FROM (
  SELECT
    TRY_CAST(flight_id AS BIGINT)              AS flight_id,
    flight_number, carrier_code, origin, destination, tail_number,
    TRY_CAST(scheduled_departure AS TIMESTAMP) AS scheduled_departure,
    TRY_CAST(actual_departure    AS TIMESTAMP) AS actual_departure,
    TRY_CAST(scheduled_arrival   AS TIMESTAMP) AS scheduled_arrival,
    TRY_CAST(actual_arrival      AS TIMESTAMP) AS actual_arrival,
    status,
    TRY_CAST(departure_delay_min AS INT)       AS departure_delay_min,
    TRY_CAST(arrival_delay_min   AS INT)       AS arrival_delay_min
  FROM '/Volumes/airline/ops_gold/landing/flights.csv'
)
FILEFORMAT = CSV
FORMAT_OPTIONS ('header' = 'true')
COPY_OPTIONS ('force' = 'true');

CREATE OR REPLACE TABLE airline.ops_gold.delay_events (
  delay_id             BIGINT,
  flight_id            BIGINT,
  cause_code           STRING  COMMENT 'Why the flight was late. Joins to ops.delay_cause_codes in the PostgreSQL reference database.',
  departure_delay_min  INT,
  arrival_delay_min    INT
) COMMENT 'One row for each flight that arrived 15 or more minutes late, with its single recorded cause.';

COPY INTO airline.ops_gold.delay_events
FROM (
  SELECT
    TRY_CAST(delay_id AS BIGINT)         AS delay_id,
    TRY_CAST(flight_id AS BIGINT)        AS flight_id,
    cause_code,
    TRY_CAST(departure_delay_min AS INT) AS departure_delay_min,
    TRY_CAST(arrival_delay_min   AS INT) AS arrival_delay_min
  FROM '/Volumes/airline/ops_gold/landing/delay_events.csv'
)
FILEFORMAT = CSV
FORMAT_OPTIONS ('header' = 'true')
COPY_OPTIONS ('force' = 'true');

-- 3. Check. Expect 3401 flights, 662 delay events, and 80.0 for on-time performance.
SELECT COUNT(*) AS flights FROM airline.ops_gold.flights;
SELECT COUNT(*) AS delay_events FROM airline.ops_gold.delay_events;
SELECT ROUND(100.0 * SUM(CASE WHEN arrival_delay_min < 15 THEN 1 ELSE 0 END) / COUNT(*), 1) AS otp_pct
FROM airline.ops_gold.flights WHERE status = 'OPERATED';

-- 4. Optional lineage demo: a gold summary table derived from the fact table.
CREATE OR REPLACE TABLE airline.ops_gold.daily_otp AS
SELECT DATE(scheduled_arrival) AS flight_date, destination,
       COUNT(*) AS operated_flights,
       SUM(CASE WHEN arrival_delay_min < 15 THEN 1 ELSE 0 END) AS on_time_flights
FROM airline.ops_gold.flights WHERE status = 'OPERATED'
GROUP BY DATE(scheduled_arrival), destination;
