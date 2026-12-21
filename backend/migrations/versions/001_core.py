from alembic import op

revision = "001"
down_revision = None


def upgrade():
    op.execute("""
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE users(id uuid PRIMARY KEY DEFAULT gen_random_uuid(), email text UNIQUE NOT NULL, name text NOT NULL, password text, google_id text UNIQUE, role text NOT NULL DEFAULT 'USER', suspended boolean DEFAULT false, mfa text, recovery jsonb, created_at timestamptz DEFAULT now());
CREATE TABLE sessions(id uuid PRIMARY KEY DEFAULT gen_random_uuid(), token text UNIQUE NOT NULL, user_id uuid REFERENCES users ON DELETE CASCADE, created_at timestamptz DEFAULT now(), seen timestamptz DEFAULT now());
CREATE TABLE codes(email text, purpose text, digest text, data jsonb, attempts int DEFAULT 0, created_at timestamptz DEFAULT now(), PRIMARY KEY(email,purpose));
CREATE TABLE counters(key text PRIMARY KEY, count int, expires timestamptz);
CREATE TABLE audit(id bigserial PRIMARY KEY, actor uuid, event text, target text, created_at timestamptz DEFAULT now());
CREATE TABLE bots(id uuid PRIMARY KEY DEFAULT gen_random_uuid(), user_id uuid NOT NULL REFERENCES users ON DELETE CASCADE, bot_name text UNIQUE NOT NULL, widget_key text UNIQUE NOT NULL, settings jsonb NOT NULL, active boolean DEFAULT true, created_at timestamptz DEFAULT now(), updated_at timestamptz DEFAULT now());
CREATE INDEX bot_owner ON bots(user_id);
""")


def downgrade():
    op.execute("DROP TABLE bots,audit,counters,codes,sessions,users")
