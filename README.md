# SQL Explorer

Módulo Python para **explorar bancos SQL** de forma uniforme: listar tabelas e colunas, inspecionar metadados, pré-visualizar dados, executar consultas ad hoc e exportar tudo para CSV — com a mesma API para SQLite, PostgreSQL, MySQL, SQL Server, Oracle e Amazon RDS.

O pacote faz parte do projeto [`explore-sql`](../) (gerenciado com [uv](https://docs.astral.sh/uv/)) e usa **SQLAlchemy 2** + **pandas** por baixo.

---

## Índice

- [Por que usar](#por-que-usar)
- [Requisitos](#requisitos)
- [Instalação](#instalação)
- [Início rápido](#início-rápido)
- [Bancos suportados](#bancos-suportados)
- [API — `SQLExplorer`](#api--sqlexplorer)
- [API — `ConnectionBuilder`](#api--connectionbuilder)
- [Schemas padrão](#schemas-padrão)
- [Notebooks](#notebooks)
- [Estrutura do pacote](#estrutura-do-pacote)
- [Boas práticas e limitações](#boas-práticas-e-limitações)
- [Solução de problemas](#solução-de-problemas)

---

## Por que usar

Em projetos de análise de dados ou EAD, é comum precisar:

1. Descobrir **quais tabelas existem** e **quais colunas** cada uma tem.
2. Ver uma **amostra** dos dados antes de montar pipelines.
3. **Exportar** tabelas inteiras para CSV para pandas, Excel ou BI.

Em vez de repetir código específico por motor (psycopg2, pymysql, pyodbc…), o `sql_explorer` centraliza isso em duas classes:

| Classe | Papel |
|--------|--------|
| `ConnectionBuilder` | Monta URLs SQLAlchemy para cada motor |
| `SQLExplorer` | Inspeciona, consulta e exporta dados |

---

## Requisitos

| Item | Versão |
|------|--------|
| Python | ≥ 3.13 |
| Gerenciador | [uv](https://docs.astral.sh/uv/) (recomendado) |

Dependências principais (já no `pyproject.toml` do repositório):

- `sqlalchemy`, `pandas`, `numpy`
- `psycopg2-binary` (PostgreSQL / RDS PostgreSQL)
- `pymysql` (MySQL / RDS MySQL)
- `pyodbc` (SQL Server)
- `oracledb` (Oracle)

Para notebooks e desenvolvimento local, instale também o grupo `dev` (`jupyterlab`, `ruff`, `rich`, etc.).

---

## Instalação

Na raiz do repositório `explore_sql`:

```bash
cd explore_sql
uv sync
```

### Usar o módulo em scripts ou notebooks

**Opção A — instalação editável** (recomendado em projetos longos):

```bash
uv pip install -e .
```

**Opção B — sem instalar** (como nos notebooks do pacote):

```python
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]  # pasta explore_sql
sys.path.insert(0, str(root))

from sql_explorer import SQLExplorer, ConnectionBuilder
```

Ou use o helper em `notebooks/_bootstrap.py`:

```python
from notebooks._bootstrap import setup_project_path

setup_project_path()
from sql_explorer import SQLExplorer
```

---

## Início rápido

### SQLite (arquivo local)

```python
from pathlib import Path
from sql_explorer import SQLExplorer

db = Path("caminho/para/banco.db").resolve()

with SQLExplorer.from_sqlite(db) as explorer:
    explorer.print_overview()
    print(explorer.list_tables())
    print(explorer.column_names("minha_tabela"))
    print(explorer.preview("minha_tabela", limit=5))
    explorer.to_csv("minha_tabela", Path("export/minha_tabela.csv"))
```

### PostgreSQL (ou qualquer URL pronta)

```python
from sql_explorer import ConnectionBuilder, SQLExplorer

url = ConnectionBuilder.postgresql(
    host="localhost",
    database="meu_banco",
    user="postgres",
    password="sua_senha",
    port=5432,
)

with SQLExplorer(url) as explorer:
    print(explorer.describe())
    df = explorer.query("SELECT * FROM vendas WHERE valor > :limite", params={"limite": 100})
```

O context manager (`with`) chama `close()` e libera o pool de conexões ao sair do bloco.

---

## Bancos suportados

| Motor | Driver Python | Método `ConnectionBuilder` | Schema padrão |
|-------|---------------|----------------------------|---------------|
| SQLite | embutido | `sqlite(path)` | — |
| PostgreSQL | `psycopg2-binary` | `postgresql(...)` | `public` |
| MySQL | `pymysql` | `mysql(...)` | — |
| SQL Server | `pyodbc` + ODBC Driver 18 | `sqlserver(...)` | `dbo` |
| Oracle | `oracledb` | `oracle(..., service_name=...)` | — |
| RDS PostgreSQL | `psycopg2-binary` | `aws_rds_postgresql(...)` | `public` (+ `sslmode=require`) |
| RDS MySQL | `pymysql` | `aws_rds_mysql(...)` | — |

### Pré-requisitos extras por plataforma

**SQL Server (Windows/Linux/macOS)**  
Instale o [ODBC Driver for SQL Server](https://learn.microsoft.com/sql/connect/odbc/download-odbc-driver-for-sql-server). O builder usa por padrão `ODBC Driver 18 for SQL Server` e `TrustServerCertificate=yes`.

**Oracle**  
Informe `service_name` (não SID legado). Exemplo: `service_name="ORCL"`.

**Amazon RDS**  
Use o endpoint da instância no console AWS. Para PostgreSQL, `aws_rds_postgresql` já adiciona `sslmode=require`.

---

## API — `SQLExplorer`

Construtor principal:

```python
SQLExplorer(connection_url: str, schema: str | None = None)
```

- `connection_url`: URL SQLAlchemy completa (ex.: `postgresql+psycopg2://...`).
- `schema`: schema/catálogo opcional; se omitido, usa o [schema padrão](#schemas-padrão) do dialeto.

### Factory

| Método | Descrição |
|--------|-----------|
| `from_sqlite(db_path)` | Atalho para `ConnectionBuilder.sqlite` + `SQLExplorer` |

### Inspeção de estrutura

| Método | Retorno | Descrição |
|--------|---------|-----------|
| `list_tables(schema=None)` | `list[str]` | Nomes das tabelas (ordenados) |
| `list_columns(table, schema=None, as_dataframe=True)` | `DataFrame` ou `list[dict]` | Metadados (nome, tipo, nullable…) |
| `column_names(table, schema=None)` | `list[str]` | Apenas nomes das colunas |
| `count_rows(table, schema=None)` | `int` | `SELECT COUNT(*)` na tabela |
| `describe(schema=None)` | `DataFrame` | Resumo: tabela, nº colunas, nomes, contagem de linhas |

### Leitura de dados

| Método | Retorno | Descrição |
|--------|---------|-----------|
| `preview(table, limit=10, schema=None)` | `DataFrame` | Primeiras linhas |
| `read_table(table, schema=None)` | `DataFrame` | Tabela inteira na memória |
| `query(sql, params=None)` | `DataFrame` | SQL arbitrário com parâmetros nomeados |

### Exportação

| Método | Retorno | Descrição |
|--------|---------|-----------|
| `to_csv(table, output_path, schema=None, index=False, encoding="utf-8")` | `Path` | Uma tabela → um CSV |
| `export_all_to_csv(output_dir, schema=None, ...)` | `dict[str, Path]` | Todas as tabelas → `{tabela}.csv` |

### Utilitários

| Método | Descrição |
|--------|-----------|
| `print_overview(schema=None)` | Visão legível no terminal (motor, schema, tabelas, colunas, contagens) |
| `close()` | `engine.dispose()` |
| `__enter__` / `__exit__` | Suporte a `with SQLExplorer(...) as explorer:` |

### Exemplo — fluxo típico de exploração

```python
with SQLExplorer(url, schema="public") as ex:
    ex.print_overview()

    for table in ex.list_tables():
        print(table, ex.count_rows(table))
        print(ex.list_columns(table).head())

    ex.export_all_to_csv("./csv_export")
```

---

## API — `ConnectionBuilder`

Classe estática que gera URLs SQLAlchemy com credenciais escapadas (`quote_plus`).

### `sqlite(db_path)`

```python
ConnectionBuilder.sqlite("data/app.db")
# sqlite:///E:/caminho/absoluto/app.db
```

### `postgresql(host, database, user, password, port=5432, sslmode=None)`

```python
ConnectionBuilder.postgresql(
    host="localhost",
    database="analytics",
    user="reader",
    password="secret",
    sslmode="prefer",  # opcional: query ?sslmode=...
)
```

### `mysql(host, database, user, password, port=3306)`

### `sqlserver(host, database, user, password, port=1433, driver="ODBC Driver 18 for SQL Server")`

### `oracle(host, service_name, user, password, port=1521)`

### `aws_rds_postgresql(endpoint, database, user, password, port=5432)`

Equivalente a `postgresql(..., sslmode="require")` com o host = endpoint RDS.

### `aws_rds_mysql(endpoint, database, user, password, port=3306)`

Equivalente a `mysql(...)` com o host = endpoint RDS.

### URL manual

Qualquer URL suportada pelo SQLAlchemy funciona:

```python
explorer = SQLExplorer("sqlite:///:memory:")
```

---

## Schemas padrão

Quando `schema` não é passado no construtor:

| Dialeto | Schema usado |
|---------|----------------|
| `postgresql` | `public` |
| `mssql` | `dbo` |
| Outros (sqlite, mysql, oracle) | `None` (comportamento nativo do inspector) |

Para listar tabelas de outro schema, passe `schema="outro"` nos métodos ou no construtor.

---

## Notebooks

A pasta [`notebooks/`](notebooks/) traz tutoriais interativos (Jupyter). Abra com:

```bash
uv run jupyter lab sql_explorer/notebooks
```

| Notebook | Conteúdo |
|----------|----------|
| [`00_modulo_rapido.ipynb`](notebooks/00_modulo_rapido.ipynb) | Tour completo da API com SQLite |
| [`01_sqlite.ipynb`](notebooks/01_sqlite.ipynb) | Arquivos `.db` / `.sqlite` locais |
| [`02_postgresql.ipynb`](notebooks/02_postgresql.ipynb) | PostgreSQL local |
| [`03_mysql.ipynb`](notebooks/03_mysql.ipynb) | MySQL / MariaDB |
| [`04_sqlserver.ipynb`](notebooks/04_sqlserver.ipynb) | Microsoft SQL Server |
| [`05_oracle.ipynb`](notebooks/05_oracle.ipynb) | Oracle Database |
| [`06_aws_rds.ipynb`](notebooks/06_aws_rds.ipynb) | RDS PostgreSQL e RDS MySQL |

Os notebooks assumem que você ajusta host, usuário, senha e caminhos de banco. Para SQLite de exemplo, aponte para um arquivo `.db` existente no seu ambiente.

Padrão de bootstrap nos notebooks:

```python
NOTEBOOKS_DIR = Path.cwd()
if NOTEBOOKS_DIR.name == "notebooks":
    PROJECT_ROOT = NOTEBOOKS_DIR.parents[1]  # raiz explore_sql
else:
    PROJECT_ROOT = NOTEBOOKS_DIR
sys.path.insert(0, str(PROJECT_ROOT))
```

---

## Estrutura do pacote

```
sql_explorer/
├── __init__.py          # exporta SQLExplorer, ConnectionBuilder
├── connections.py       # ConnectionBuilder — URLs por motor
├── explorer.py          # SQLExplorer — inspeção e exportação
├── notebooks/           # exemplos Jupyter por motor
│   ├── _bootstrap.py    # adiciona explore_sql ao sys.path
│   ├── 00_modulo_rapido.ipynb
│   └── 01_sqlite.ipynb … 06_aws_rds.ipynb
└── README.md            # este arquivo
```

---

## Boas práticas e limitações

### Segurança

- **Não commite** senhas em notebooks; prefira variáveis de ambiente ou `.env` local (fora do Git).
- `query()` aceita SQL livre — use apenas em ambientes confiáveis ou com usuário de leitura.
- Parâmetros nomeados (`:nome`) evitam SQL injection em consultas dinâmicas.

### Desempenho e memória

- `read_table()` e `export_all_to_csv()` carregam **tabelas inteiras** na RAM. Em bases grandes, use `preview()`, `query()` com `LIMIT` ou exportação por lotes (fora do escopo atual do módulo).
- `describe()` executa `COUNT(*)` por tabela; em catálogos enormes pode ser lento.

### Escopo do módulo

- Foco em **exploração e exportação**, não em migrations, DDL ou transações complexas.
- Não substitui ferramentas como DBeaver ou `pg_dump`; complementa workflows em Python/pandas.

### Credenciais em produção

```python
import os
from sql_explorer import ConnectionBuilder, SQLExplorer

url = ConnectionBuilder.postgresql(
    host=os.environ["PG_HOST"],
    database=os.environ["PG_DATABASE"],
    user=os.environ["PG_USER"],
    password=os.environ["PG_PASSWORD"],
)

with SQLExplorer(url) as explorer:
    explorer.print_overview()
```

---

## Solução de problemas

| Sintoma | Causa provável | O que fazer |
|---------|----------------|-------------|
| `unable to open database file` (SQLite) | Caminho inválido ou pasta inexistente | Use `Path(...).resolve()` e confira permissões |
| `No module named 'sql_explorer'` | Pacote não no `PYTHONPATH` | `uv sync`, `pip install -e .` ou bootstrap dos notebooks |
| Erro ODBC / SQL Server | Driver não instalado | Instale ODBC Driver 17/18; ajuste `driver=` se necessário |
| `OperationalError` em RDS | Security group / SSL | Libere IP na AWS; use `aws_rds_postgresql` (SSL) |
| Tabelas vazias com PostgreSQL | Schema errado | Passe `schema="public"` ou o schema do seu app |
| Oracle: falha de conexão | `service_name` incorreto | Confira no `tnsnames.ora` ou console Oracle |
| Caracteres estranhos no CSV | Encoding | `to_csv(..., encoding="utf-8")` (padrão) ou `utf-8-sig` para Excel |

---

## Referência rápida de import

```python
from sql_explorer import SQLExplorer, ConnectionBuilder
```

---

## Licença e contribuição

Este módulo integra o projeto **explore-sql**. Para evoluir o código, edite `explorer.py` e `connections.py`, rode `ruff check sql_explorer` na raiz do repositório e atualize os notebooks correspondentes quando adicionar novos motores ou métodos.
