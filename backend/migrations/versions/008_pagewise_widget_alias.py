from alembic import op

revision = "008"
down_revision = "007"


def upgrade():
    op.execute("""
        create table bot_aliases (
            slug text primary key,
            bot_id uuid unique not null references bots on delete cascade
        );
        with renamed as (
            update bots set bot_name = 'pagewise', settings = case
                when lower(settings->>'name') in ('botwebai', 'bot web ai')
                    then jsonb_set(settings, '{name}', '"Pagewise"')
                else settings end
            where bot_name = 'bot-web-ai'
            returning id
        )
        insert into bot_aliases (slug, bot_id) select 'bot-web-ai', id from renamed;
    """)


def downgrade():
    op.execute("""
        update bots set bot_name = 'bot-web-ai'
        where bot_name = 'pagewise' and id = (
            select bot_id from bot_aliases where slug = 'bot-web-ai'
        );
        drop table bot_aliases;
    """)
