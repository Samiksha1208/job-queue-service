import psycopg
from psycopg.rows import dict_row

from jobqueue.core.settings import database_url


def connect() -> psycopg.Connection:
    url = database_url()
    return psycopg.connect(
        host=url.host,
        port=url.port,
        user=url.username,
        password=url.password,
        dbname=url.database,
        row_factory=dict_row,
    )