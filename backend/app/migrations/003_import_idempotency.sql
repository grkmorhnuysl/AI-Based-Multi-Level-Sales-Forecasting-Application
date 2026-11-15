CREATE TABLE import_idempotency_key (
    key text PRIMARY KEY CHECK (key ~ '^[A-Za-z0-9._:-]{1,128}$'),
    request_sha256 text NOT NULL CHECK (request_sha256 ~ '^[0-9a-f]{64}$')
);
