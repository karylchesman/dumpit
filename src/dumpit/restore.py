import json
import tarfile
import tempfile
from pathlib import Path

import pymysql.connections

from dumpit.connection import build_conn


def _load_manifest(backup_dir: Path) -> dict:
    manifest_path = backup_dir / "manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError(f"manifest.json não encontrado em {backup_dir}")
    return json.loads(manifest_path.read_text(encoding="utf-8"))


def _execute_sql_file(conn: pymysql.connections.Connection, sql_path: Path) -> None:
    sql = sql_path.read_text(encoding="utf-8")
    with conn.cursor() as cur:
        for statement in sql.split(";"):
            stmt = statement.strip()
            if stmt and not stmt.startswith("--"):
                try:
                    cur.execute(stmt)
                except Exception as e:
                    raise RuntimeError(f"Erro ao executar statement em {sql_path.name}:\n{stmt[:120]}\n{e}") from e
    conn.commit()


def restore_schema(conn: pymysql.connections.Connection, schema_dir: Path, tables: list[str]) -> None:
    for table in tables:
        sql_file = schema_dir / f"{table}.sql"
        if not sql_file.exists():
            raise FileNotFoundError(f"Schema não encontrado: {sql_file}")
        print(f"  ↳ schema: {table}")
        _execute_sql_file(conn, sql_file)


def load_data(conn: pymysql.connections.Connection, table: str, data_dir: Path) -> None:
    tsv_path = data_dir / f"{table}.tsv"
    if not tsv_path.exists():
        raise FileNotFoundError(f"Arquivo de dados não encontrado: {tsv_path}")
    sql = (
        f"LOAD DATA LOCAL INFILE %s "
        f"INTO TABLE `{table}` "
        f"FIELDS TERMINATED BY '\\t' OPTIONALLY ENCLOSED BY '\"' "
        f"LINES TERMINATED BY '\\n'"
    )
    with conn.cursor() as cur:
        cur.execute(sql, (str(tsv_path),))
    conn.commit()


def run_restore(
    host: str,
    port: int,
    user: str,
    password: str,
    database: str,
    input_path: Path,
) -> None:
    # Se for tar.gz, extrai para tempdir
    cleanup_dir = None
    backup_dir = input_path

    if input_path.is_file() and input_path.suffix in (".gz", ".tgz") or str(input_path).endswith(".tar.gz"):
        tmp = tempfile.mkdtemp(prefix="dumpit_restore_")
        cleanup_dir = Path(tmp)
        print(f"Extraindo {input_path.name}...")
        with tarfile.open(input_path, "r:gz") as tar:
            tar.extractall(tmp)
        # O conteúdo fica dentro de uma subpasta com o nome do backup
        subdirs = list(cleanup_dir.iterdir())
        backup_dir = subdirs[0] if len(subdirs) == 1 else cleanup_dir

    try:
        manifest = _load_manifest(backup_dir)
        tables = manifest["tables"]
        schema_dir = backup_dir / "schema"
        data_dir = backup_dir / "data"

        print(f"Restaurando banco '{database}' em {host}:{port}")
        print(f"Tabelas ({len(tables)}): {', '.join(tables)}")

        conn = build_conn(host, port, user, password, database, local_infile=True)
        try:
            with conn.cursor() as cur:
                cur.execute("SET FOREIGN_KEY_CHECKS=0")
            try:
                print("Restaurando schemas...")
                restore_schema(conn, schema_dir, tables)
                print("Carregando dados...")
                for table in tables:
                    print(f"  ↳ dados: {table}")
                    load_data(conn, table, data_dir)
            finally:
                with conn.cursor() as cur:
                    cur.execute("SET FOREIGN_KEY_CHECKS=1")
                conn.commit()
        finally:
            conn.close()

        print("Restore concluído.")
    finally:
        if cleanup_dir is not None:
            import shutil
            shutil.rmtree(cleanup_dir, ignore_errors=True)
