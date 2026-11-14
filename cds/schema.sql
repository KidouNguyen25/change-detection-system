DO $$
BEGIN
    CREATE EXTENSION IF NOT EXISTS postgis;
EXCEPTION WHEN OTHERS THEN
    NULL;
END $$;

CREATE TABLE IF NOT EXISTS users (
    id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    username      text NOT NULL,
    password_hash text NOT NULL,
    display_name  text NOT NULL DEFAULT '',
    role          text NOT NULL DEFAULT 'user' CHECK (role IN ('user', 'admin')),
    is_active     boolean NOT NULL DEFAULT true,
    created_at    timestamptz NOT NULL DEFAULT now(),
    last_login_at timestamptz
);
CREATE UNIQUE INDEX IF NOT EXISTS users_username_key ON users (lower(username));

CREATE TABLE IF NOT EXISTS sessions (
    id         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id    uuid NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    token_hash text NOT NULL UNIQUE,
    created_at timestamptz NOT NULL DEFAULT now(),
    expires_at timestamptz NOT NULL
);

CREATE TABLE IF NOT EXISTS jobs (
    id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    name        text NOT NULL DEFAULT '',
    job_type    text NOT NULL CHECK (job_type IN ('uav', 'flycam', 'sentinel2')),
    status      text NOT NULL DEFAULT 'waiting_images'
                CHECK (status IN ('waiting_images', 'submitted', 'queued', 'running', 'done', 'failed')),
    source      text NOT NULL DEFAULT 'web' CHECK (source IN ('web', 'api', 'scan')),
    progress    double precision NOT NULL DEFAULT 0 CHECK (progress BETWEEN 0 AND 1),
    step        text NOT NULL DEFAULT '',
    message     text NOT NULL DEFAULT '',
    params      jsonb NOT NULL DEFAULT '{}',
    metadata    jsonb NOT NULL DEFAULT '{}',
    before_image text,
    after_image  text,
    warnings    jsonb NOT NULL DEFAULT '[]',
    result      jsonb,
    created_by  uuid REFERENCES users (id) ON DELETE SET NULL,
    attempts    integer NOT NULL DEFAULT 0,
    created_at  timestamptz NOT NULL DEFAULT now(),
    queued_at   timestamptz,
    started_at  timestamptz,
    finished_at timestamptz,
    saved_at    timestamptz
);
ALTER TABLE jobs ADD COLUMN IF NOT EXISTS archived_at timestamptz;
ALTER TABLE jobs ADD COLUMN IF NOT EXISTS saved_at timestamptz;
CREATE INDEX IF NOT EXISTS jobs_queue_idx ON jobs (status, queued_at);
CREATE INDEX IF NOT EXISTS jobs_created_idx ON jobs (created_at DESC);
CREATE INDEX IF NOT EXISTS jobs_created_by_idx ON jobs (created_by);
CREATE INDEX IF NOT EXISTS jobs_saved_idx ON jobs (saved_at);

CREATE TABLE IF NOT EXISTS api_keys (
    id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id      uuid NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    name         text NOT NULL CHECK (char_length(name) <= 60),
    prefix       text NOT NULL,
    key_hash     text NOT NULL UNIQUE,
    created_at   timestamptz NOT NULL DEFAULT now(),
    expires_at   timestamptz,
    last_used_at timestamptz,
    revoked_at   timestamptz
);
CREATE INDEX IF NOT EXISTS api_keys_user_idx ON api_keys (user_id);

CREATE TABLE IF NOT EXISTS login_attempts (
    id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    username      text NOT NULL,
    ip            text NOT NULL,
    success       boolean NOT NULL,
    created_at    timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS login_attempts_check_idx ON login_attempts (username, ip, created_at);

CREATE TABLE IF NOT EXISTS user_secrets (
    id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         uuid NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    kind            text NOT NULL CHECK (kind IN ('earth_engine')),
    ciphertext      text NOT NULL,
    key_fingerprint text NOT NULL,
    ee_project      text,
    created_at      timestamptz NOT NULL DEFAULT now(),
    updated_at      timestamptz NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX IF NOT EXISTS user_secrets_user_kind ON user_secrets (user_id, kind);
CREATE INDEX IF NOT EXISTS user_secrets_user_idx ON user_secrets (user_id);