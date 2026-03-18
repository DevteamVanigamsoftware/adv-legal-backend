import json
import psycopg2

with psycopg2.connect(dbname = "aavanam",user = "postgres",host = "127.0.0.1",password = "postgres",) as conn:
    with conn.cursor() as cur:
        with open('media/Upload_file/Json/Classification.json') as my_file:
            data = json.load(my_file)
            cur.execute(""" create table if not exists files_worksheet(
                id integer, field_name text, field_id text) """)
            query_sql = """ insert into files_worksheet
                select * from json_populate_record(NULL::files_worksheet, %s) """
            cur.execute(query_sql, (json.dumps(data),))