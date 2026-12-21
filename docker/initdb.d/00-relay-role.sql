-- Runs once, on the first start of the postgres image (empty data volume).
-- Creates the relay role, which can read only the views in the schema `relay`.
\getenv relay_password RELAY_DB_PASSWORD
\getenv owner POSTGRES_USER
CREATE ROLE enw_relay LOGIN PASSWORD :'relay_password';
CREATE SCHEMA relay AUTHORIZATION :"owner";
GRANT USAGE ON SCHEMA relay TO enw_relay;
-- The relay queries relay_clients without a schema.
ALTER ROLE enw_relay SET search_path = relay;
-- Covers the relay view the migration creates later, also when it is re-created.
ALTER DEFAULT PRIVILEGES FOR ROLE :"owner" IN SCHEMA relay
    GRANT SELECT ON TABLES TO enw_relay;
