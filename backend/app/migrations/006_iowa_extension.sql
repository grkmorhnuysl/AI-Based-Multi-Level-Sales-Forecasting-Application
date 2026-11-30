CREATE TABLE dataset_profile (
    id text PRIMARY KEY,
    currency text NOT NULL,
    geography text NOT NULL,
    customer_type text NOT NULL,
    industry text NOT NULL,
    source_url text NOT NULL,
    target_definition text NOT NULL
);
INSERT INTO dataset_profile VALUES
    ('online-retail-ii', 'GBP', 'country', 'retail_buyer', 'online_retail',
     'https://archive.ics.uci.edu/dataset/502/online+retail+ii', 'positive_gross_revenue'),
    ('iowa-class-e', 'USD', 'county_fips', 'licensed_retail_store', 'class_e_liquor_wholesale',
     'https://data.iowa.gov/catalog/dataset/1051', 'positive_gross_sales_dollars_by_order_month');
ALTER TABLE dataset ADD COLUMN profile_id text NOT NULL DEFAULT 'online-retail-ii'
    REFERENCES dataset_profile(id) CHECK (profile_id = 'online-retail-ii');

CREATE TABLE iowa_dataset (
    id uuid PRIMARY KEY,
    profile_id text NOT NULL DEFAULT 'iowa-class-e'
        REFERENCES dataset_profile(id) CHECK (profile_id = 'iowa-class-e'),
    name text NOT NULL,
    source_version text NOT NULL,
    sha256 text NOT NULL UNIQUE CHECK (sha256 ~ '^[0-9a-f]{64}$'),
    source_bytes bigint NOT NULL CHECK (source_bytes > 0),
    first_month date NOT NULL,
    last_month date NOT NULL CHECK (last_month >= first_month),
    statistics jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE iowa_sale (
    dataset_id uuid NOT NULL REFERENCES iowa_dataset(id),
    invoice_id text NOT NULL,
    ordered_on date NOT NULL CHECK (ordered_on < DATE '2025-09-01' OR ordered_on >= DATE '2026-01-01'),
    county_fips text CHECK (county_fips ~ '^19[0-9]{3}$'),
    sku text NOT NULL,
    store_id text NOT NULL,
    bottles bigint NOT NULL CHECK (bottles > 0),
    cents bigint NOT NULL CHECK (cents > 0),
    PRIMARY KEY (dataset_id, invoice_id)
);
CREATE INDEX iowa_sale_dates ON iowa_sale (dataset_id, ordered_on);

CREATE TABLE iowa_month (
    dataset_id uuid NOT NULL REFERENCES iowa_dataset(id),
    scope text NOT NULL CHECK (scope IN ('company', 'region', 'product', 'customer')),
    entity text NOT NULL,
    month date NOT NULL,
    cents bigint NOT NULL CHECK (cents > 0),
    bottles bigint NOT NULL CHECK (bottles > 0),
    PRIMARY KEY (dataset_id, scope, entity, month)
);
CREATE INDEX iowa_month_window ON iowa_month (dataset_id, scope, month);

CREATE TABLE iowa_external_snapshot (
    sha256 text PRIMARY KEY CHECK (sha256 ~ '^[0-9a-f]{64}$'),
    series text NOT NULL,
    source text NOT NULL,
    version text NOT NULL,
    geography text NOT NULL,
    published_at date NOT NULL,
    revised_at date CHECK (revised_at >= published_at),
    observations jsonb NOT NULL
);
CREATE INDEX iowa_external_series_date
    ON iowa_external_snapshot (series, geography, published_at DESC, revised_at DESC);

CREATE TABLE iowa_model (
    id uuid PRIMARY KEY,
    dataset_id uuid NOT NULL REFERENCES iowa_dataset(id),
    scope text NOT NULL CHECK (scope IN ('company', 'region', 'product', 'customer')),
    origin date NOT NULL CHECK (EXTRACT(DAY FROM origin) = 1),
    requested_method text NOT NULL,
    status text NOT NULL CHECK (status IN ('Pending', 'Processing', 'Completed', 'Failed')),
    version text NOT NULL,
    error_code text,
    artifact jsonb,
    artifact_sha256 text CHECK (artifact_sha256 ~ '^[0-9a-f]{64}$'),
    CHECK ((status = 'Completed') = (artifact IS NOT NULL AND artifact_sha256 IS NOT NULL)),
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (dataset_id, scope, origin, requested_method, version)
);
CREATE INDEX iowa_model_pending ON iowa_model (created_at)
    WHERE status IN ('Pending', 'Processing');

CREATE TABLE iowa_forecast (
    id uuid PRIMARY KEY,
    model_id uuid NOT NULL REFERENCES iowa_model(id),
    entity text NOT NULL,
    horizon integer NOT NULL CHECK (horizon BETWEEN 1 AND 12),
    points jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (model_id, entity, horizon)
);

CREATE TABLE iowa_scenario (
    id uuid PRIMARY KEY,
    forecast_id uuid NOT NULL REFERENCES iowa_forecast(id),
    assumptions jsonb NOT NULL,
    points jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);
