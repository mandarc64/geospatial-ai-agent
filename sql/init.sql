CREATE EXTENSION IF NOT EXISTS postgis;
CREATE TABLE IF NOT EXISTS airports (
    ident text PRIMARY KEY,
    name text NOT NULL,
    airport_type text NOT NULL,
    municipality text,
    latitude double precision NOT NULL CHECK (latitude BETWEEN -90 AND 90),
    longitude double precision NOT NULL CHECK (longitude BETWEEN -180 AND 180),
    geog geography(Point, 4326) GENERATED ALWAYS AS
      (ST_SetSRID(ST_MakePoint(longitude, latitude), 4326)
       ::geography) STORED
);
CREATE INDEX IF NOT EXISTS airports_geog_idx
    ON airports USING GIST (geog);
CREATE ROLE geo_reader LOGIN PASSWORD 'local_reader_change_me';
GRANT CONNECT ON DATABASE geoai TO geo_reader;
GRANT USAGE ON SCHEMA public TO geo_reader;
GRANT SELECT ON airports TO geo_reader;
ALTER ROLE geo_reader SET default_transaction_read_only = on;
ALTER ROLE geo_reader SET statement_timeout = '5s';
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
