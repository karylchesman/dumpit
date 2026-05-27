# Dumpit

## About

`dumpit` is a command-line tool for logical backup and restore of MySQL databases. It combines `mysqldump` for exporting schemas with direct data export via Python, generating a structured directory with SQL schema and TSV files per table. The restore uses `LOAD DATA LOCAL INFILE` to efficiently reimport data.

## Key Features

- **Table-by-table logical backup**: exports the complete database schema and a `.tsv` data file per table, enabling easy inspection and selective restoration.
- **Optional compression**: when using `--compress`, the backup directory is packaged as `.tar.gz` at the end.
- **Restore from directory or compressed file**: accepts both a backup directory and a `.tar.gz` file directly, automatically extracting when necessary.
- **Metadata manifest**: writes a `manifest.json` with backup information (host, database, tables, date/time), used by restore to ensure order and integrity.
- **Secure password prompt**: password can be provided via argument or entered interactively via prompt, avoiding exposure in shell history.

## Development

To run the project locally and contribute, you will need:

- **`uv`** — dependency manager and virtual environment ([installation guide](https://docs.astral.sh/uv/getting-started/installation/))
- **`mysqldump`** — MySQL client utility, required at runtime:

```bash
sudo apt install mysql-client-core-8.0
```

Clone the repository and install dependencies:

```bash
git clone <repository-url>
cd <project-directory>
uv sync
```

Run the tool directly via `uv`, without needing to install:

```bash
uv run dumpit --help
```

## Build

The project uses `uv` to generate the distributable package:

```bash
uv build
```

The `.whl` artifact will be generated in the `dist/` directory.

## Installation

**Runtime requirement:** `mysqldump` must be installed on the system where the tool is executed.

```bash
sudo apt install mysql-client-core-8.0
```

With the `.whl` file generated (or downloaded from a release), install via `pip`:

```bash
pip install dist/dumpit-*.whl
```

Verify the installation:

```bash
dumpit --help
```

## Usage

```
dumpit [-h] [--version] {backup,restore} ...
```

### Global Arguments

| Argument     | Description                     |
| ------------ | ------------------------------- |
| `--version`  | Displays tool version and exits |
| `-h, --help` | Displays help and exits         |

---

### `backup` — Perform database backup

```
dumpit backup -u USER -d DATABASE -o DIR [options]
```

| Argument                  | Required | Description                                    |
| ------------------------- | -------- | ---------------------------------------------- |
| `-u, --user USER`         | Yes      | MySQL user                                     |
| `-d, --database DATABASE` | Yes      | Database name                                  |
| `-o, --output DIR`        | Yes      | Backup destination directory                   |
| `-H, --host HOST`         | No       | MySQL host (default: `localhost`)              |
| `-P, --port PORT`         | No       | MySQL port (default: `3306`)                   |
| `-p, --password PASSWORD` | No       | MySQL password (interactive prompt if omitted) |
| `--compress`              | No       | Compresses backup to `.tar.gz` at the end      |

**Examples:**

```bash
# Simple backup with password prompt
dumpit backup -u root -d my_database -o ./backups

# Backup with custom host/port and compression
dumpit backup -H 192.168.1.10 -P 3307 -u admin -d my_database -o ./backups --compress
```

---

### `restore` — Restore a backup

> **Requirement:** the MySQL server must have `local_infile=ON` enabled.

```bash
dumpit restore -u USER -d DATABASE -i PATH [options]
```

| Argument                  | Required | Description                                    |
| ------------------------- | -------- | ---------------------------------------------- |
| `-u, --user USER`         | Yes      | MySQL user                                     |
| `-d, --database DATABASE` | Yes      | Database name                                  |
| `-i, --input PATH`        | Yes      | Backup directory or `.tar.gz` file             |
| `-H, --host HOST`         | No       | MySQL host (default: `localhost`)              |
| `-P, --port PORT`         | No       | MySQL port (default: `3306`)                   |
| `-p, --password PASSWORD` | No       | MySQL password (interactive prompt if omitted) |

**Examples:**

```bash
# Restore from a backup directory
dumpit restore -u root -d my_database -i ./backups/backup_my_database_20260527_120000

# Restore from a compressed file
dumpit restore -u root -d my_database -i ./backups/backup_my_database_20260527_120000.tar.gz
```
