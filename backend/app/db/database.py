import os 

import psycopg2
from dotenv import load_dotenv
from psycopg2.pool import ThreadedConnectionPool, PoolError

load_dotenv()

connection_pool = ThreadedConnectionPool(
    minconn=1,
    maxconn=10,
    host=os.getenv("PGHOST"),
    port=int(os.getenv("PGPORT")),
    dbname=os.getenv("PGDATABASE"),
    user=os.getenv("PGUSER"),
    password=os.getenv("PGPASSWORD"),
    sslmode=os.getenv("PGSSLMODE"),
    connect_timeout=15,
)

class DatabaseUnavailableError(Exception):
    """Database connection is unavailab"""

def get_connection():
    for attempt in range(2):
        conn = None
        try:
            conn = connection_pool.getconn()
            if conn.closed:
                connection_pool.putconn(conn,close=True)
                continue
            with conn.cursor() as cur:
                cur.execute("select 1")
                cur.fetchone()
            return conn
        except (psycopg2.Error, PoolError) as error:
            if conn is not None:
                try:
                    connection_pool.putconn(conn, close=True)
                except PoolError:
                    pass
            if attempt == 1:
                raise DatabaseUnavailableError(
                    "Database connection is unavailable"
                ) from error
    raise DatabaseUnavailableError(
        "Database connection is unavailable"
    )
        
        
def release_connection(conn):
    if conn is None:
        return
    
    if conn.closed:
        connection_pool.putconn(conn, close=True)
        return

    try:
        conn.rollback()
    except psycopg2.Error:
        connection_pool.putconn(conn, close=True)
        return
    
    connection_pool.putconn(conn)

def close_connection_pool():
    connection_pool.closeall()