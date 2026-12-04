"""Exercise ownership and row-level security against a disposable PostgreSQL database."""

import os
import time
from urllib.parse import urlsplit

from flask_migrate import check, upgrade
from sqlalchemy import text

database = os.environ["RECIPE_TEST_POSTGRES_URL"]
target = urlsplit(database)
assert target.hostname in {"127.0.0.1", "localhost"} and target.path == "/recipe_box_ci"
os.environ["DATABASE_URL"] = database
os.environ.pop("REDIS_URL", None)

from app import app
from model import db, Recipe

OWNER = "3fcfe498-5ad4-45ad-88c3-bd92c224fa71"
OTHER = "8d2f4b3d-43c2-4f15-8021-17af3315f223"

with app.app_context():
    upgrade(revision="9bc42f58b1ea")
    with db.engine.begin() as connection:
        connection.execute(text("CREATE ROLE anon NOLOGIN"))
        connection.execute(text("CREATE ROLE authenticated NOLOGIN"))
        connection.execute(text("""
            CREATE FUNCTION public.rls_auto_enable() RETURNS event_trigger
            LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog AS $$
            DECLARE
                command record;
            BEGIN
                FOR command IN SELECT * FROM pg_event_trigger_ddl_commands()
                LOOP
                    IF command.schema_name = 'public' AND command.object_type = 'table' THEN
                        EXECUTE format('ALTER TABLE %s ENABLE ROW LEVEL SECURITY', command.object_identity);
                    END IF;
                END LOOP;
            END;
            $$
        """))
        connection.execute(text("""
            CREATE EVENT TRIGGER ensure_rls ON ddl_command_end WHEN TAG IN ('CREATE TABLE')
            EXECUTE FUNCTION public.rls_auto_enable()
        """))
        connection.execute(text("""
            GRANT EXECUTE ON FUNCTION public.rls_auto_enable() TO PUBLIC, anon, authenticated
        """))
    upgrade()
    check()
    with db.engine.connect() as connection:
        for role in ("anon", "authenticated", "recipe_box_runtime"):
            assert not connection.execute(text("""
                SELECT has_function_privilege(:role, 'public.rls_auto_enable()', 'EXECUTE')
            """), {"role": role}).scalar_one(), role
        connection.execute(text("GRANT CREATE ON SCHEMA public TO anon"))
        connection.execute(text("SET LOCAL ROLE anon"))
        connection.execute(text("CREATE TABLE public.rls_trigger_probe (id integer)"))
        assert connection.execute(text("""
            SELECT relrowsecurity FROM pg_class WHERE oid = 'public.rls_trigger_probe'::regclass
        """)).scalar_one()
        connection.rollback()
    db.session.add(Recipe(title="Other user's recipe", instructions="Read", owner_id=OTHER))
    db.session.commit()
    other_id = Recipe.query.filter_by(owner_id=OTHER).one().id

app.config.update(ACCOUNT_AUTH=True, TESTING=True)
client = app.test_client()
with client.session_transaction() as session:
    session.update(recipe_account_id=OWNER, recipe_account_exp=time.time() + 300, csrf_token="test")
assert client.post("/add", data={
    "csrf_token": "test", "title": "Owner's rice", "instructions": "Cook.",
    "tags": "quick", "ing_name": "Rice", "ing_amount": "1", "ing_unit": "cup",
}).status_code == 302
assert client.get(f"/recipe/{other_id}").status_code == 404
assert client.get("/?q=Rice&tag=quick").status_code == 200

with app.app_context(), db.engine.begin() as connection:
    connection.execute(text("SET LOCAL ROLE recipe_box_runtime"))
    connection.execute(text("SELECT set_config('recipe_box.user_id', :owner, true)"), {"owner": OWNER})
    assert connection.execute(text("SELECT count(*) FROM recipe")).scalar_one() == 1
    assert connection.execute(text("SELECT count(*) FROM recipe WHERE id=:id"), {"id": other_id}).scalar_one() == 0
    assert connection.execute(text("SELECT count(*) FROM recipe_ingredient")).scalar_one() == 1
    assert connection.execute(text("SELECT count(*) FROM audit_event")).scalar_one() == 1
print("PostgreSQL migrations, account boundary, SQL row policies, tags and audit writes passed.")
