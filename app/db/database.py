import os 
from dotenv import load_dotenv
from psycopg2.pool import ThreadedConnectionPool 

load_dotenv()

connection_pool = ThreadedConnectionPool(
    minconn=1,
    maxconn=5,
    host=os.getenv("PGHOST"),
    port=int(os.getenv("PGPORT")),
    dbname=os.getenv("PGDATABASE"),
    user=os.getenv("PGUSER"),
    password=os.getenv("PGPASSWORD"),
    sslmode=os.getenv("PGSSLMODE"),
    connect_timeout=15,
)
def get_connection():
    return connection_pool.getconn()

def release_connection(conn):
    if conn.closed:
        connection_pool.putconn(conn, close=True)
        return

    try:
        conn.rollback()
    except Exception:
        connection_pool.putconn(conn, close=True)
        return

    connection_pool.putconn(conn)