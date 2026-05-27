import os
import pymysql
import pymysql.cursors


def build_conn(
    host: str,
    port: int,
    user: str,
    password: str,
    database: str,
    local_infile: bool = False,
) -> pymysql.connections.Connection:
    return pymysql.connect(
        host=host,
        port=port,
        user=user,
        password=password,
        database=database,
        charset="utf8mb4",
        local_infile=local_infile,
        cursorclass=pymysql.cursors.Cursor,
    )


def mysqldump_env(password: str) -> dict:
    """Retorna env com MYSQL_PWD para não expor a senha em argumentos de processo."""
    env = os.environ.copy()
    env["MYSQL_PWD"] = password
    return env
