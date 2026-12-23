-- Run from the postgres maintenance database with the app and test clients stopped.
do $$
declare
    suffix text;
    old_name text;
    new_name text;
begin
    foreach suffix in array array['dev', 'test'] loop
        old_name := 'botweb_' || suffix;
        new_name := 'pagewise_' || suffix;
        if exists (select 1 from pg_database where datname = old_name) then
            if exists (select 1 from pg_database where datname = new_name) then
                raise exception 'Both % and % exist. Resolve the collision before renaming.', old_name, new_name;
            end if;
            execute format('alter database %I rename to %I', old_name, new_name);
        end if;
    end loop;
end $$;
