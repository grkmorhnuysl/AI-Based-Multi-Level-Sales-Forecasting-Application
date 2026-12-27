-- Only the restricted API role reads user data. The migration owner and
-- background worker retain access to all queues. Zero denotes unassigned history.
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'sales_workspace_api') THEN
        CREATE ROLE sales_workspace_api NOLOGIN;
    END IF;
    IF EXISTS (SELECT FROM pg_roles WHERE rolname = 'sales_workspace_api'
               AND (rolsuper OR rolbypassrls OR rolcanlogin)) THEN
        RAISE EXCEPTION 'Unsafe sales_workspace_api role';
    END IF;
    EXECUTE format('GRANT USAGE ON SCHEMA %I TO sales_workspace_api', current_schema());
END $$;

ALTER TABLE dataset DROP CONSTRAINT dataset_canonical_sha256_key;
ALTER TABLE import_idempotency_key DROP CONSTRAINT import_idempotency_key_pkey;

DO $$
DECLARE t text;
BEGIN
    FOREACH t IN ARRAY ARRAY['dataset', 'import_attempt', 'import_idempotency_key'] LOOP
        EXECUTE format('ALTER TABLE %I ADD COLUMN owner_id uuid NOT NULL
            DEFAULT ''00000000-0000-0000-0000-000000000000''', t);
        EXECUTE format('ALTER TABLE %I ALTER COLUMN owner_id SET DEFAULT
            coalesce(nullif(current_setting(''sales.owner'', true), '''')::uuid,
                     ''00000000-0000-0000-0000-000000000000''::uuid)', t);
        EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
        EXECUTE format('CREATE POLICY own_rows ON %I TO sales_workspace_api
            USING (owner_id = nullif(current_setting(''sales.owner'', true), '''')::uuid
                   AND owner_id <> ''00000000-0000-0000-0000-000000000000'')', t);
    END LOOP;
    FOREACH t IN ARRAY ARRAY['sale', 'training_run', 'model_version', 'forecast_run',
                             'automl_profile'] LOOP
        EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
        EXECUTE format('CREATE POLICY own_dataset ON %I TO sales_workspace_api
            USING (dataset_id IN (SELECT id FROM dataset))', t);
    END LOOP;
END $$;

ALTER TABLE dataset ADD UNIQUE (owner_id, canonical_sha256);
ALTER TABLE import_idempotency_key ADD PRIMARY KEY (owner_id, key);
ALTER TABLE evaluation ENABLE ROW LEVEL SECURITY;
CREATE POLICY own_model ON evaluation TO sales_workspace_api
    USING (model_id IN (SELECT id FROM model_version));
ALTER TABLE forecast_point ENABLE ROW LEVEL SECURITY;
CREATE POLICY own_forecast ON forecast_point TO sales_workspace_api
    USING (run_id IN (SELECT id FROM forecast_run));

GRANT SELECT, INSERT ON dataset, import_attempt, import_idempotency_key, sale,
    training_run, forecast_run, automl_profile TO sales_workspace_api;
GRANT SELECT ON evaluation, model_version, forecast_point TO sales_workspace_api;
GRANT UPDATE ON training_run, forecast_run, automl_profile, model_version TO sales_workspace_api;
