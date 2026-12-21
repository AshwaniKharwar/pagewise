from alembic import op

revision = "005"
down_revision = "004"


def upgrade():
    op.execute("""
    create table rooms(id uuid primary key default gen_random_uuid(),bot_id uuid references bots on delete cascade, visitor_id uuid references visitors on delete cascade,session_id text,visitor_name text,status text default 'WAITING',expires timestamptz default now()+interval '30 seconds',joined timestamptz,ended text,closed timestamptz,created timestamptz default now(),updated timestamptz default now(),owner_typing timestamptz,visitor_typing timestamptz);
    create table messages(id uuid primary key default gen_random_uuid(),room_id uuid references rooms on delete cascade,sender text,content text,created_at timestamptz default now());
    create index room_history on messages(room_id,created_at);
    create table events(id bigserial primary key,bot_id uuid references bots on delete cascade,room_id uuid references rooms on delete cascade,payload jsonb,created_at timestamptz default now());
    create index bot_events on events(bot_id,id);
    """)


def downgrade():
    op.execute("drop table events,messages,rooms")
