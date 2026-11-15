CREATE TABLE dataset (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    canonical_sha256 text NOT NULL UNIQUE CHECK (canonical_sha256 ~ '^[0-9a-f]{64}$'),
    raw_sha256 text CHECK (raw_sha256 ~ '^[0-9a-f]{64}$'),
    schema_version text NOT NULL CHECK (btrim(schema_version) <> ''),
    policy_version text NOT NULL CHECK (btrim(policy_version) <> ''),
    currency text NOT NULL CHECK (currency = 'GBP'),
    date_convention text NOT NULL CHECK (btrim(date_convention) <> ''),
    source jsonb NOT NULL CHECK (jsonb_typeof(source) = 'object'),
    coverage jsonb NOT NULL CHECK (jsonb_typeof(coverage) = 'object'),
    created_at timestamptz NOT NULL DEFAULT now(),
    CHECK (raw_sha256 IS NOT DISTINCT FROM (source ->> 'raw_sha256'))
);

CREATE TABLE import_attempt (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    dataset_id uuid REFERENCES dataset (id),
    canonical_sha256 text CHECK (canonical_sha256 ~ '^[0-9a-f]{64}$'),
    total_count bigint NOT NULL DEFAULT 0 CHECK (total_count >= 0),
    valid_count bigint NOT NULL DEFAULT 0 CHECK (valid_count BETWEEN 0 AND total_count),
    issue_count bigint NOT NULL DEFAULT 0 CHECK (issue_count >= 0),
    committed_count bigint NOT NULL DEFAULT 0 CHECK (committed_count IN (0, valid_count)),
    issues jsonb NOT NULL DEFAULT '[]' CHECK (jsonb_typeof(issues) = 'array'),
    error_code text,
    created_at timestamptz NOT NULL DEFAULT now(),
    CHECK (committed_count = 0 OR (dataset_id IS NOT NULL AND error_code IS NULL)),
    CHECK (jsonb_array_length(issues) <= issue_count)
);

CREATE TABLE sale (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    dataset_id uuid NOT NULL REFERENCES dataset (id),
    sale_date date NOT NULL,
    invoice_no text NOT NULL CHECK (btrim(invoice_no) <> '' AND btrim(invoice_no) !~* '^c'),
    product_id text NOT NULL CHECK (btrim(product_id) <> ''),
    customer_id text CHECK (btrim(customer_id) <> ''),
    country text CHECK (btrim(country) <> ''),
    quantity numeric(20,0) NOT NULL CHECK (quantity > 0 AND quantity <> 'NaN'::numeric),
    unit_price numeric(20,4) NOT NULL CHECK (unit_price > 0 AND unit_price <> 'NaN'::numeric),
    revenue numeric(20,4) NOT NULL CHECK (revenue = quantity * unit_price),
    source_sheet text NOT NULL CHECK (btrim(source_sheet) <> ''),
    source_row bigint NOT NULL CHECK (source_row > 0),
    description text,
    UNIQUE (dataset_id, source_sheet, source_row)
);

CREATE INDEX sale_dataset_date ON sale (dataset_id, sale_date);
CREATE INDEX sale_dataset_product_date ON sale (dataset_id, product_id, sale_date);
CREATE INDEX sale_dataset_customer_date ON sale (dataset_id, customer_id, sale_date)
    WHERE customer_id IS NOT NULL;
CREATE INDEX sale_dataset_country_date ON sale (dataset_id, country, sale_date)
    WHERE country IS NOT NULL;

CREATE FUNCTION reject_dataset_revision() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'Dataset snapshots are immutable' USING ERRCODE = '23514';
END;
$$;

CREATE TRIGGER immutable_dataset
    BEFORE UPDATE ON dataset FOR EACH ROW EXECUTE FUNCTION reject_dataset_revision();
