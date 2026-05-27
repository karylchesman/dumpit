# Dumpit

## About

`dumpit` é uma ferramenta de linha de comando para backup e restore lógico de bancos de dados MySQL. Ela combina o `mysqldump` para exportar schemas com exportação direta de dados via Python, gerando um diretório estruturado com schema SQL e arquivos TSV por tabela. O restore usa `LOAD DATA LOCAL INFILE` para reimportar os dados de forma eficiente.

## Key Features

- **Backup lógico por tabela**: exporta o schema completo do banco e um arquivo de dados `.tsv` por tabela, facilitando inspeção e restauração seletiva.
- **Compressão opcional**: ao usar `--compress`, o diretório de backup é empacotado em `.tar.gz` ao final.
- **Restore de diretório ou arquivo comprimido**: aceita tanto um diretório de backup quanto um `.tar.gz` diretamente, extraindo automaticamente quando necessário.
- **Manifest de metadados**: grava um `manifest.json` com informações do backup (host, banco, tabelas, data/hora), usado pelo restore para garantir ordem e integridade.
- **Prompt seguro de senha**: a senha pode ser fornecida via argumento ou digitada interativamente via prompt, evitando exposição no histórico do shell.

## Desenvolvimento

Para rodar o projeto localmente e contribuir, você precisará de:

- **`uv`** — gerenciador de dependências e ambiente virtual ([guia de instalação](https://docs.astral.sh/uv/getting-started/installation/))
- **`mysqldump`** — utilitário do cliente MySQL, necessário em tempo de execução:

```bash
sudo apt install mysql-client-core-8.0
```

Clone o repositório e instale as dependências:

```bash
git clone <url-do-repositório>
cd <diretório-do-projeto>
uv sync
```

Execute a ferramenta diretamente pelo `uv`, sem precisar instalar:

```bash
uv run dumpit --help
```

## Build

O projeto usa `uv` para gerar o pacote distributável:

```bash
uv build
```

O artefato `.whl` será gerado no diretório `dist/`.

## Instalação

**Requisito de runtime:** o `mysqldump` deve estar instalado no sistema onde a ferramenta for executada.

```bash
sudo apt install mysql-client-core-8.0
```

Com o arquivo `.whl` gerado (ou baixado de uma release), instale via `pip`:

```bash
pip install dist/dumpit-*.whl
```

Verifique a instalação:

```bash
dumpit --help
```

## Usage

```
dumpit [-h] [--version] {backup,restore} ...
```

### Argumentos globais

| Argumento    | Descrição                          |
| ------------ | ---------------------------------- |
| `--version`  | Exibe a versão da ferramenta e sai |
| `-h, --help` | Exibe a ajuda e sai                |

---

### `backup` — Realizar backup do banco de dados

```
dumpit backup -u USER -d DATABASE -o DIR [opções]
```

| Argumento                 | Obrigatório | Descrição                                     |
| ------------------------- | ----------- | --------------------------------------------- |
| `-u, --user USER`         | Sim         | Usuário do MySQL                              |
| `-d, --database DATABASE` | Sim         | Nome do banco de dados                        |
| `-o, --output DIR`        | Sim         | Diretório de destino do backup                |
| `-H, --host HOST`         | Não         | Host do MySQL (padrão: `localhost`)           |
| `-P, --port PORT`         | Não         | Porta do MySQL (padrão: `3306`)               |
| `-p, --password SENHA`    | Não         | Senha do MySQL (prompt interativo se omitida) |
| `--compress`              | Não         | Comprime o backup em `.tar.gz` ao final       |

**Exemplos:**

```bash
# Backup simples com prompt de senha
dumpit backup -u root -d meu_banco -o ./backups

# Backup com host/porta customizados e compressão
dumpit backup -H 192.168.1.10 -P 3307 -u admin -d meu_banco -o ./backups --compress
```

---

### `restore` — Restaurar um backup

> **Requisito:** o servidor MySQL deve ter `local_infile=ON` habilitado.

```bash
dumpit restore -u USER -d DATABASE -i PATH [opções]
```

| Argumento                 | Obrigatório | Descrição                                     |
| ------------------------- | ----------- | --------------------------------------------- |
| `-u, --user USER`         | Sim         | Usuário do MySQL                              |
| `-d, --database DATABASE` | Sim         | Nome do banco de dados                        |
| `-i, --input PATH`        | Sim         | Diretório ou arquivo `.tar.gz` do backup      |
| `-H, --host HOST`         | Não         | Host do MySQL (padrão: `localhost`)           |
| `-P, --port PORT`         | Não         | Porta do MySQL (padrão: `3306`)               |
| `-p, --password SENHA`    | Não         | Senha do MySQL (prompt interativo se omitida) |

**Exemplos:**

```bash
# Restaurar a partir de um diretório de backup
dumpit restore -u root -d meu_banco -i ./backups/backup_meu_banco_20260527_120000

# Restaurar a partir de um arquivo comprimido
dumpit restore -u root -d meu_banco -i ./backups/backup_meu_banco_20260527_120000.tar.gz
```
