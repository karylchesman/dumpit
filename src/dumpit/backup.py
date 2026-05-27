import csv
import json
import subprocess
import tarfile
import shutil
from datetime import datetime
from pathlib import Path

import pymysql.connections

from dumpit.connection import build_conn, mysqldump_env


def list_tables(conn: pymysql.connections.Connection) -> list[str]:
    with conn.cursor() as cur:
        cur.execute("SHOW TABLES")
        return [row[0] for row in cur.fetchall()]


def _run_mysqldump(args: list[str], password: str) -> str:
    result = subprocess.run(
        args,
        capture_output=True,
        text=True,
        env=mysqldump_env(password),
    )
    if result.returncode != 0:
        raise RuntimeError(f"mysqldump falhou:\n{result.stderr.strip()}")
    return result.stdout


def dump_schema(
    host: str,
    port: int,
    user: str,
    password: str,
    database: str,
    tables: list[str],
    output_dir: Path,
) -> None:
    base_args = [
        "mysqldump",
        f"--host={host}",
        f"--port={port}",
        f"--user={user}",
        "--no-data",
        "--skip-comments",
        "--routines",
        "--triggers",
    ]

    # schema completo
    full_sql = _run_mysqldump(base_args + [database], password)
    (output_dir / "schema.sql").write_text(full_sql, encoding="utf-8")

    # um arquivo por tabela
    schema_dir = output_dir / "schema"
    schema_dir.mkdir(exist_ok=True)
    for table in tables:
        sql = _run_mysqldump(base_args + [database, table], password)
        (schema_dir / f"{table}.sql").write_text(sql, encoding="utf-8")


def export_data(
    conn: pymysql.connections.Connection,
    table: str,
    data_dir: Path,
) -> None:
    dest = data_dir / f"{table}.tsv"
    with conn.cursor() as cur:
        cur.execute(f"SELECT * FROM `{table}`")
        rows = cur.fetchall()
    with dest.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh, delimiter="\t", lineterminator="\n")
        # None → \N (convenção MySQL para NULL em LOAD DATA)
        writer.writerows(
            ["\\N" if v is None else v for v in row]
            for row in rows
        )


def write_manifest(output_dir: Path, host: str, database: str, tables: list[str]) -> None:
    manifest = {
        "host": host,
        "database": database,
        "created_at": datetime.utcnow().isoformat(timespec="seconds") + "Z",
        "tables": tables,
    }
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def compress_backup(backup_dir: Path) -> Path:
    archive = backup_dir.with_suffix(".tar.gz")
    with tarfile.open(archive, "w:gz") as tar:
        tar.add(backup_dir, arcname=backup_dir.name)
    shutil.rmtree(backup_dir)
    return archive


def run_backup(
    host: str,
    port: int,
    user: str,
    password: str,
    database: str,
    output_dir: Path,
    compress: bool,
) -> Path:
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    backup_dir = output_dir / f"backup_{database}_{timestamp}"
    backup_dir.mkdir(parents=True, exist_ok=True)
    data_dir = backup_dir / "data"
    data_dir.mkdir()

    conn = build_conn(host, port, user, password, database)
    try:
        tables = list_tables(conn)
        print(f"Tabelas encontradas ({len(tables)}): {', '.join(tables)}")

        print("Exportando schemas...")
        dump_schema(host, port, user, password, database, tables, backup_dir)

        print("Exportando dados...")
        for table in tables:
            print(f"  → {table}")
            export_data(conn, table, data_dir)

        write_manifest(backup_dir, host, database, tables)
    finally:
        conn.close()

    if compress:
        print("Comprimindo backup...")
        result = compress_backup(backup_dir)
        print(f"Backup concluído: {result}")
        return result

    print(f"Backup concluído: {backup_dir}")
    return backup_dir
