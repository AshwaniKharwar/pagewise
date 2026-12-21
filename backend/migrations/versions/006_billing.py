from alembic import op

revision = "006"
down_revision = "005"


def upgrade():
    op.execute("""
    create table subscriptions(id uuid primary key default gen_random_uuid(),owner uuid references users on delete restrict,provider_id text unique,plan text not null,status text default 'PENDING',starts timestamptz,ends timestamptz,scheduled text,created timestamptz default now());
    create unique index single_mandate on subscriptions(owner) where status in ('PENDING','ACTIVE','FAILED','CANCELLED','REVIEW');
    create table payments(id text primary key,subscription_id uuid references subscriptions,amount int,created timestamptz default now());
    create table provider_events(id text primary key,kind text,created timestamptz default now());
    create table grants(id uuid primary key default gen_random_uuid(),owner uuid references users on delete cascade,plan text,actor uuid,reason text,expires timestamptz,revoked timestamptz);
    create table mail_queue(id text primary key,recipient text,subject text,body text);
    alter table bots add preferred boolean default false;
    """)


def downgrade():
    op.execute(
        "alter table bots drop preferred;drop table mail_queue,grants,payments,provider_events,subscriptions"
    )
