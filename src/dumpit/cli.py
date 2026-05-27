import argparse
import getpass
import sys
from pathlib import Path

from dumpit import __version__
from dumpit.backup import run_backup
from dumpit.restore import run_restore


def _add_conn_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("-H", "--host", default="localhost", help="Host do MySQL (padrão: localhost)")
    parser.add_argument("-P", "--port", type=int, default=3306, help="Porta do MySQL (padrão: 3306)")
    parser.add_argument("-u", "--user", required=True, help="Usuário do MySQL")
    parser.add_argument("-p", "--password", default=None, help="Senha do MySQL (prompt interativo se omitida)")
    parser.add_argument("-d", "--database", required=True, help="Nome do banco de dados")


def _resolve_password(args: argparse.Namespace) -> str:
    if args.password is not None:
        return args.password
    return getpass.getpass(f"Senha para {args.user}@{args.host}: ")


def _cmd_backup(args: argparse.Namespace) -> None:
    password = _resolve_password(args)
    output_dir = Path(args.output).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    run_backup(
        host=args.host,
        port=args.port,
        user=args.user,
        password=password,
        database=args.database,
        output_dir=output_dir,
        compress=args.compress,
    )


def _cmd_restore(args: argparse.Namespace) -> None:
    password = _resolve_password(args)
    input_path = Path(args.input).resolve()
    if not input_path.exists():
        print(f"Erro: '{input_path}' não encontrado.", file=sys.stderr)
        sys.exit(1)
    run_restore(
        host=args.host,
        port=args.port,
        user=args.user,
        password=password,
        database=args.database,
        input_path=input_path,
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="dumpit",
        description="Backup e restore lógico de bancos MySQL.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # --- backup ---
    p_backup = subparsers.add_parser("backup", help="Realiza backup do banco de dados")
    _add_conn_args(p_backup)
    p_backup.add_argument(
        "-o", "--output",
        required=True,
        metavar="DIR",
        help="Diretório de destino do backup",
    )
    p_backup.add_argument(
        "--compress",
        action="store_true",
        help="Comprime o backup em .tar.gz ao final",
    )
    p_backup.set_defaults(func=_cmd_backup)

    # --- restore ---
    p_restore = subparsers.add_parser(
        "restore",
        help="Restaura um backup (diretório ou .tar.gz). Requer local_infile=ON no MySQL.",
    )
    _add_conn_args(p_restore)
    p_restore.add_argument(
        "-i", "--input",
        required=True,
        metavar="PATH",
        help="Diretório ou arquivo .tar.gz do backup",
    )
    p_restore.set_defaults(func=_cmd_restore)

    args = parser.parse_args()
    try:
        args.func(args)
    except KeyboardInterrupt:
        print("\nInterrompido.", file=sys.stderr)
        sys.exit(130)
    except Exception as e:
        print(f"Erro: {e}", file=sys.stderr)
        sys.exit(1)
