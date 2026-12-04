"""Restrict direct execution of Supabase's automatic RLS function."""

from alembic import op

revision = "1d2ec4b615f8"
down_revision = "9bc42f58b1ea"
branch_labels = None
depends_on = None


def upgrade():
    if op.get_bind().dialect.name != "postgresql":
        return

    op.execute("""
        DO $$
        BEGIN
            IF pg_catalog.to_regprocedure('public.rls_auto_enable()') IS NULL THEN
                RETURN;
            END IF;

            REVOKE EXECUTE ON FUNCTION public.rls_auto_enable() FROM PUBLIC;
            IF EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'anon') THEN
                REVOKE EXECUTE ON FUNCTION public.rls_auto_enable() FROM anon;
            END IF;
            IF EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'authenticated') THEN
                REVOKE EXECUTE ON FUNCTION public.rls_auto_enable() FROM authenticated;
            END IF;
        END
        $$;
    """)


def downgrade():
    # Keep the restricted grants if the application schema is rolled back.
    pass
