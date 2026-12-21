from alembic import op

revision = "002"
down_revision = "001"


def upgrade():
    op.execute("""
    create table objects(key text primary key,owner uuid not null,public boolean, deleting boolean default false);
    create table sources(id uuid primary key default gen_random_uuid(),bot_id uuid references bots on delete cascade,name text,kind text,content text,object_key text,version int default 1,active_version int,status text default 'PENDING',created_at timestamptz default now());
    create table visitors(id uuid primary key default gen_random_uuid(),bot_id uuid references bots on delete cascade,token text,profile jsonb,created_at timestamptz default now(),updated_at timestamptz default now(),unique(bot_id,token));
    create table conversations(id uuid primary key default gen_random_uuid(),bot_id uuid references bots on delete cascade,visitor_id uuid references visitors on delete cascade,session_id text,message text,response text,created_at timestamptz default now());
    create index chat_history on conversations(bot_id,visitor_id,created_at);
    """)


def downgrade():
    op.execute("drop table objects,sources,conversations,visitors")
