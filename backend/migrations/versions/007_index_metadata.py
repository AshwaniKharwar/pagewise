from alembic import op

revision = "007"
down_revision = "006"


def upgrade():
    op.execute("""
        alter table sources add column digest text, add column pipeline text;
        update sources set digest=encode(sha256(convert_to(content,'UTF8')),'hex')
        where kind='URL';
        create index source_digest on sources(bot_id,kind,digest);
        alter table chunks add column page int, add column heading text;
    """)


def downgrade():
    op.execute("""
        alter table chunks drop column heading, drop column page;
        alter table sources drop column pipeline, drop column digest;
    """)
