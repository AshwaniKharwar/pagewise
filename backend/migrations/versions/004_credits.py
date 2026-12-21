from alembic import op

revision = "004"
down_revision = "003"


def upgrade():
    op.execute("""
    create table credits(owner uuid references users on delete cascade,request_id text,bot_id uuid references bots on delete set null,scope text,created_at timestamptz default now(),result jsonb,primary key(owner,request_id));
    create index monthly on credits(owner,created_at);
    create table usage_events(id bigserial primary key,bot_id uuid,operation text,model text,metrics jsonb,created_at timestamptz default now());
    """)


def downgrade():
    op.execute("drop table credits,usage_events")
