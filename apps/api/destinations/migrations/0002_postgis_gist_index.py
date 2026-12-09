from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("destinations", "0001_initial"),
    ]

    operations = [
        migrations.RunSQL(
            sql="""
            CREATE EXTENSION IF NOT EXISTS postgis;
            CREATE INDEX IF NOT EXISTS idx_poi_postgis_geog
            ON poi USING GIST (
                (ST_SetSRID(ST_MakePoint(longitude::double precision, latitude::double precision), 4326)::geography)
            );
            """,
            reverse_sql="DROP INDEX IF EXISTS idx_poi_postgis_geog;",
        )
    ]