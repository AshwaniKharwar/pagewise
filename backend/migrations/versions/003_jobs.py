from alembic import op

revision = "003"
down_revision = "002"


def upgrade():
    op.execute("""
    create table jobs(id uuid primary key default gen_random_uuid(),source_id uuid references sources on delete cascade,version int,attempts int default 0,due timestamptz default now(),lease uuid,unique(source_id,version));
    create index due_jobs on jobs(due);
    create table chunks(source_id uuid references sources on delete cascade,version int,ordinal int,content text,model text,embedding vector(1536),primary key(source_id,version,ordinal));
    create index lexical on chunks using gin(to_tsvector('simple',content));
    """)


def downgrade():
    op.execute("drop table chunks,jobs")
