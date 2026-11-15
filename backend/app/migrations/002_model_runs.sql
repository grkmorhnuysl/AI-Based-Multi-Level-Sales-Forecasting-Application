CREATE DOMAIN series_scope AS text CHECK (VALUE IN ('company', 'country', 'product', 'customer'));
CREATE DOMAIN series_target AS text CHECK (VALUE IN ('revenue', 'quantity'));
CREATE DOMAIN run_status AS text CHECK (VALUE IN ('Pending', 'Processing', 'Completed', 'Failed'));

CREATE TABLE training_run (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    dataset_id uuid NOT NULL REFERENCES dataset (id),
    scope series_scope NOT NULL,
    target series_target NOT NULL,
    experiment_version text NOT NULL CHECK (btrim(experiment_version) <> ''),
    split jsonb NOT NULL CHECK (jsonb_typeof(split) = 'object'),
    cohort jsonb CHECK (jsonb_typeof(cohort) = 'object'),
    environment jsonb CHECK (jsonb_typeof(environment) = 'object'),
    status run_status NOT NULL DEFAULT 'Pending',
    stage text,
    reason text,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (id, dataset_id, scope, target)
);

CREATE TABLE model_version (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    training_run_id uuid NOT NULL,
    dataset_id uuid NOT NULL,
    scope series_scope NOT NULL,
    target series_target NOT NULL,
    algorithm text NOT NULL CHECK (btrim(algorithm) <> ''),
    fit_start date NOT NULL,
    fit_end date NOT NULL CHECK (fit_end >= fit_start),
    artifact_path text NOT NULL CHECK (btrim(artifact_path) <> ''),
    artifact_sha256 text NOT NULL CHECK (artifact_sha256 ~ '^[0-9a-f]{64}$'),
    selection_reason text NOT NULL CHECK (btrim(selection_reason) <> ''),
    created_at timestamptz NOT NULL DEFAULT now(),
    FOREIGN KEY (training_run_id, dataset_id, scope, target)
        REFERENCES training_run (id, dataset_id, scope, target),
    UNIQUE (id, dataset_id, scope, target, fit_end)
);

CREATE TABLE evaluation (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    model_id uuid NOT NULL REFERENCES model_version (id),
    partition text NOT NULL CHECK (partition IN ('validation', 'test')),
    origin date NOT NULL,
    horizon integer NOT NULL CHECK (horizon > 0),
    metrics jsonb NOT NULL CHECK (jsonb_typeof(metrics) = 'object'),
    predictions_path text NOT NULL CHECK (btrim(predictions_path) <> ''),
    UNIQUE (model_id, partition, origin, horizon)
);

CREATE TABLE forecast_run (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    dataset_id uuid NOT NULL,
    model_id uuid NOT NULL,
    scope series_scope NOT NULL,
    target series_target NOT NULL,
    entity_id text,
    fit_end date NOT NULL,
    fiscal_start date NOT NULL CHECK (
        extract(month FROM fiscal_start) = 12 AND extract(day FROM fiscal_start) = 1
        AND fiscal_start > date_trunc('month', fit_end::timestamp)::date
    ),
    returned_horizon integer NOT NULL DEFAULT 12 CHECK (returned_horizon = 12),
    total_horizon integer NOT NULL CHECK (
        total_horizon = returned_horizon
            + (extract(year FROM fiscal_start) - extract(year FROM fit_end)) * 12
            + extract(month FROM fiscal_start) - extract(month FROM fit_end) - 1
    ),
    status run_status NOT NULL DEFAULT 'Pending',
    reason text,
    provenance jsonb CHECK (jsonb_typeof(provenance) = 'object'),
    created_at timestamptz NOT NULL DEFAULT now(),
    CHECK (
        (scope = 'company' AND entity_id IS NULL)
        OR (scope <> 'company' AND entity_id IS NOT NULL AND btrim(entity_id) <> '')
    ),
    FOREIGN KEY (model_id, dataset_id, scope, target, fit_end)
        REFERENCES model_version (id, dataset_id, scope, target, fit_end)
);

CREATE TABLE forecast_point (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    run_id uuid NOT NULL REFERENCES forecast_run (id),
    target_month date NOT NULL CHECK (extract(day FROM target_month) = 1),
    value numeric(20,4) NOT NULL CHECK (value >= 0 AND value <> 'NaN'::numeric),
    UNIQUE (run_id, target_month)
);

CREATE INDEX model_dataset_series_created ON model_version (dataset_id, scope, target, created_at DESC, id);
CREATE INDEX forecast_dataset_series_created ON forecast_run (dataset_id, scope, target, created_at DESC, id)
    WHERE status = 'Completed';
