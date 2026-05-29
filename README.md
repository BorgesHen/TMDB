# TMDB Movies Data Pipeline

Projeto de engenharia de dados desenvolvido para construir um pipeline completo a partir da API da **TMDB (The Movie Database)**, com foco no domínio de **filmes**.

O pipeline cobre o fluxo completo:

```text
Python → Google Cloud Storage (Bronze) → BigQuery External Tables → dbt Silver → dbt Gold
```

A entrega final disponibiliza um modelo analítico no BigQuery, organizado em fatos, dimensões e tabelas de relacionamento, pronto para responder perguntas de negócio sobre filmes, gêneros, produtoras, idiomas e reviews.

---

## 1. Objetivo

Construir um pipeline de dados completo com:

- Extração de dados via Python;
- Armazenamento bruto no Google Cloud Storage;
- Leitura da camada bronze no BigQuery por external tables;
- Transformações com dbt-core;
- Camada silver materializada como tabelas;
- Camada gold materializada como views;
- Modelo final orientado a consumo analítico.

---

## 2. Arquitetura

```text
                ┌─────────────────────┐
                │      TMDB API        │
                └──────────┬──────────┘
                           │
                           │ Python
                           ▼
                ┌─────────────────────┐
                │ Google Cloud Storage │
                │       Bronze         │
                └──────────┬──────────┘
                           │
                           │ BigQuery External Tables
                           ▼
                ┌─────────────────────┐
                │      BigQuery        │
                │       Bronze         │
                └──────────┬──────────┘
                           │
                           │ dbt-core
                           ▼
                ┌─────────────────────┐
                │      BigQuery        │
                │       Silver         │
                │  Tabelas tratadas   │
                └──────────┬──────────┘
                           │
                           │ dbt-core
                           ▼
                ┌─────────────────────┐
                │      BigQuery        │
                │        Gold          │
                │   Views analíticas   │
                └─────────────────────┘
```

---

## 3. Fonte de dados

A fonte de dados utilizada é a API da TMDB.

Endpoints utilizados:

| Endpoint | Finalidade |
|---|---|
| `/discover/movie` | Descoberta inicial dos filmes e geração dos `movie_id` |
| `/movie/{movie_id}` | Detalhamento dos filmes |
| `/genre/movie/list` | Lista de referência de gêneros |
| `/movie/{movie_id}/reviews` | Reviews dos filmes |

Filtros utilizados no endpoint `/discover/movie`:

```text
primary_release_date.gte = 2000-01-01
vote_count.gte = 100
include_adult = false
include_video = false
sort_by = popularity.desc
```

---

## 4. Tecnologias utilizadas

- Python 3.12
- requests
- pandas
- pyarrow
- python-dotenv
- Google Cloud Storage
- BigQuery
- dbt-core
- dbt-bigquery
- Google Cloud CLI
- OAuth / Application Default Credentials

---

## 5. Estrutura do projeto

```text
TMDB/
│
├── README.md
├── requirements.txt
├── constraints.txt
├── .env.example
├── .gitignore
│
├── scripts/
│   ├── tmdb_client.py
│   ├── extract_genres.py
│   ├── extract_discover_movies.py
│   ├── extract_movie_details.py
│   ├── extract_movie_reviews.py
│   └── upload_to_gcs.py
│
├── sql/
│   └── create_external_tables.sql
│
└── dbt/
    ├── dbt_project.yml
    ├── profiles.yml.example
    ├── macros/
    │   └── generate_schema_name.sql
    │
    └── models/
        ├── bronze/
        │   └── sources.yml
        │
        ├── silver/
        │   ├── schema.yml
        │   ├── silver_movies.sql
        │   ├── silver_movie_details.sql
        │   ├── silver_genres.sql
        │   ├── silver_movie_reviews.sql
        │   ├── silver_production_companies.sql
        │   ├── silver_movie_companies.sql
        │   ├── silver_spoken_languages.sql
        │   └── silver_movie_languages.sql
        │
        └── gold/
            ├── schema.yml 
            ├── gold_ft_movies.sql
            ├── gold_dm_movie.sql
            ├── gold_dm_date.sql
            ├── gold_dm_genre.sql
            ├── gold_movie_genres.sql
            ├── gold_ft_movie_reviews.sql
            ├── gold_dm_company.sql
            ├── gold_movie_companies.sql
            ├── gold_dm_language.sql
            └── gold_movie_languages.sql
```

---

## 6. Camada Bronze

A camada bronze mantém os dados brutos ou quase brutos, organizados por entidade e por data de extração.

Estrutura no Google Cloud Storage:

```text
gs://tmdb-bronze-movies/movies/extraction_date=YYYY-MM-DD/discover_movie_page_001.parquet

gs://tmdb-bronze-movies/movie_details/extraction_date=YYYY-MM-DD/movie_details_batch_001.parquet

gs://tmdb-bronze-movies/movie_reviews/extraction_date=YYYY-MM-DD/movie_reviews_batch_001.parquet

gs://tmdb-bronze-movies/genres/extraction_date=YYYY-MM-DD/movie_genres.parquet
```

Cada arquivo contém colunas técnicas de controle, como:

```text
extraction_date
etl_extraction_datetime
```

---

## 7. Camada Silver

A camada silver é responsável por:

- Tipagem dos dados;
- Deduplicação;
- Padronização de nomes;
- Separação de entidades;
- Explosão de arrays com `UNNEST`;
- Organização dos dados para modelagem analítica.

Modelos silver:

| Modelo | Descrição |
|---|---|
| `silver_movies` | Filmes vindos do endpoint `/discover/movie` |
| `silver_movie_details` | Detalhes dos filmes vindos do endpoint `/movie/{movie_id}` |
| `silver_genres` | Tabela de referência de gêneros |
| `silver_movie_reviews` | Reviews dos filmes |
| `silver_production_companies` | Produtoras extraídas de `production_companies` |
| `silver_movie_companies` | Relação filme x produtora |
| `silver_spoken_languages` | Idiomas extraídos de `spoken_languages` |
| `silver_movie_languages` | Relação filme x idioma |

---

## 8. Camada Gold

A camada gold é o modelo analítico final, materializado como views no BigQuery.

Modelos gold:

| View | Tipo | Grão |
|---|---|---|
| `ft_movies` | Fato | 1 linha por filme |
| `dm_movie` | Dimensão | 1 linha por filme |
| `dm_date` | Dimensão | 1 linha por data |
| `dm_genre` | Dimensão | 1 linha por gênero |
| `movie_genres` | Relacionamento N:N | 1 linha por filme/gênero |
| `ft_movie_reviews` | Fato | 1 linha por review |
| `dm_company` | Dimensão | 1 linha por produtora |
| `movie_companies` | Relacionamento N:N | 1 linha por filme/produtora |
| `dm_language` | Dimensão | 1 linha por idioma |
| `movie_languages` | Relacionamento N:N | 1 linha por filme/idioma |

As tabelas `movie_genres`, `movie_companies` e `movie_languages` representam relações muitos-para-muitos. Elas foram separadas da fato principal para evitar duplicação de linhas e risco de double counting em análises.

---

## 9. Pré-requisitos

### 9.1. Python

Recomendado:

```bash
Python 3.12
```

### 9.2. Google Cloud

É necessário ter:

- Projeto no Google Cloud;
- Bucket no Cloud Storage;
- Datasets no BigQuery:
  - `bronze`
  - `silver`
  - `gold`
- Google Cloud CLI instalado;
- Autenticação OAuth configurada.

### 9.3. Variáveis de ambiente

Crie um arquivo `.env` na raiz do projeto com base no `.env.example`.

Exemplo:

```env
TMDB_API_TOKEN=cole_seu_token_tmdb_aqui
TMDB_LANGUAGE=pt-BR

GCP_PROJECT_ID=tmdb-data-pipeline-497717
GCS_BUCKET_NAME=tmdb-bronze-movies
```

O arquivo `.env` não deve ser enviado para o GitHub.

---

## 10. Instalação

Crie e ative o ambiente virtual:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

Instale as dependências:

```bash
python -m pip install --upgrade pip setuptools wheel
python -m pip install --no-cache-dir -r requirements.txt -c constraints.txt
```

Verifique as versões do dbt:

```bash
dbt --version
```

Versões utilizadas no projeto:

```text
dbt-core==1.10.22
dbt-bigquery==1.10.3
```

---

## 11. Autenticação no Google Cloud

Este projeto utiliza OAuth / Application Default Credentials, sem chave JSON de service account.

Execute:

```bash
gcloud auth login
gcloud config set project tmdb-data-pipeline-497717
gcloud auth application-default login
gcloud auth application-default set-quota-project tmdb-data-pipeline-497717
```

Essa abordagem evita versionamento de credenciais sensíveis no repositório.

---

## 12. Execução da extração

### 12.1. Extrair gêneros

```bash
python scripts/extract_genres.py
```

### 12.2. Extrair filmes via discover

Exemplo para 1.000 filmes:

```bash
python scripts/extract_discover_movies.py --target-movies 1000
```

### 12.3. Extrair detalhes dos filmes

```bash
python scripts/extract_movie_details.py --batch-size 100
```

### 12.4. Extrair reviews

```bash
python scripts/extract_movie_reviews.py --max-review-pages 1 --batch-size 500
```

As reviews foram limitadas por quantidade de páginas para evitar crescimento excessivo da base e respeitar boas práticas de consumo da API.

---

## 13. Upload da bronze para o GCS

Primeiro, execute em modo simulação:

```bash
python scripts/upload_to_gcs.py --dry-run
```

Depois, faça o upload real:

```bash
python scripts/upload_to_gcs.py
```

Também é possível subir por entidade:

```bash
python scripts/upload_to_gcs.py --entity genres
python scripts/upload_to_gcs.py --entity movies
python scripts/upload_to_gcs.py --entity movie_details
python scripts/upload_to_gcs.py --entity movie_reviews
```

---

## 14. External tables no BigQuery

O arquivo abaixo contém a criação das external tables:

```text
sql/create_external_tables.sql
```

SQL utilizado:

```sql
create or replace external table `tmdb-data-pipeline-497717.bronze.movies`
options (
  format = 'PARQUET',
  uris = ['gs://tmdb-bronze-movies/movies/*.parquet']
);

create or replace external table `tmdb-data-pipeline-497717.bronze.movie_details`
options (
  format = 'PARQUET',
  uris = ['gs://tmdb-bronze-movies/movie_details/*.parquet']
);

create or replace external table `tmdb-data-pipeline-497717.bronze.movie_reviews`
options (
  format = 'PARQUET',
  uris = ['gs://tmdb-bronze-movies/movie_reviews/*.parquet']
);

create or replace external table `tmdb-data-pipeline-497717.bronze.genres`
options (
  format = 'PARQUET',
  uris = ['gs://tmdb-bronze-movies/genres/*.parquet']
);
```

---

## 15. Execução do dbt

Entre na pasta do projeto dbt:

```bash
cd dbt
```

Valide a conexão:

```bash
dbt debug --profiles-dir .
```

Execute a camada silver:

```bash
dbt run --select path:models/silver --profiles-dir .
```

Execute a camada gold:

```bash
dbt run --select path:models/gold --profiles-dir .
```

Execute os testes:

```bash
dbt test --profiles-dir .
```

Gere a documentação:

```bash
dbt docs generate --profiles-dir .
dbt docs serve --profiles-dir .
```

---

## 16. Validações no BigQuery

### 16.1. Conferir modelos gold criados

```sql
select
  table_name,
  table_type
from `tmdb-data-pipeline-497717.gold.INFORMATION_SCHEMA.TABLES`
order by table_name;
```

Resultado esperado:

```text
dm_company
dm_date
dm_genre
dm_language
dm_movie
ft_movie_reviews
ft_movies
movie_companies
movie_genres
movie_languages
```

### 16.2. Conferir volume da silver e gold

```sql
select
  'silver_movies' as tabela,
  count(*) as total,
  count(distinct movie_id_tmdb) as unicos
from `tmdb-data-pipeline-497717.silver.silver_movies`

union all

select
  'silver_movie_details' as tabela,
  count(*) as total,
  count(distinct movie_id_tmdb) as unicos
from `tmdb-data-pipeline-497717.silver.silver_movie_details`

union all

select
  'gold.ft_movies' as tabela,
  count(*) as total,
  count(distinct movie_key) as unicos
from `tmdb-data-pipeline-497717.gold.ft_movies`;
```

### 16.3. Conferir duplicidade na fato principal

```sql
select
  movie_key,
  count(*) as qtd
from `tmdb-data-pipeline-497717.gold.ft_movies`
group by movie_key
having count(*) > 1;
```

Resultado esperado: zero linhas.

### 16.4. Conferir duplicidade em relações N:N

```sql
select
  movie_key,
  genre_key,
  count(*) as qtd
from `tmdb-data-pipeline-497717.gold.movie_genres`
group by movie_key, genre_key
having count(*) > 1;
```

```sql
select
  movie_key,
  company_key,
  count(*) as qtd
from `tmdb-data-pipeline-497717.gold.movie_companies`
group by movie_key, company_key
having count(*) > 1;
```

```sql
select
  movie_key,
  language_key,
  count(*) as qtd
from `tmdb-data-pipeline-497717.gold.movie_languages`
group by movie_key, language_key
having count(*) > 1;
```

Resultado esperado: zero linhas.

---

## 17. Perguntas de negócio respondidas

### 17.1. Quantos filmes existem por ano?

```sql
select
  d.year,
  count(*) as total_filmes
from `tmdb-data-pipeline-497717.gold.ft_movies` f
left join `tmdb-data-pipeline-497717.gold.dm_date` d
  on f.release_date_key = d.date_key
group by d.year
order by d.year;
```

### 17.2. Quais gêneros aparecem com mais frequência?

```sql
select
  genre_name,
  count(distinct movie_key) as total_filmes
from `tmdb-data-pipeline-497717.gold.movie_genres`
group by genre_name
order by total_filmes desc;
```

### 17.3. Quais gêneros têm maior receita total e média?

```sql
select
  mg.genre_name,
  count(distinct f.movie_key) as total_filmes,
  sum(f.revenue) as receita_total,
  avg(f.revenue) as receita_media
from `tmdb-data-pipeline-497717.gold.ft_movies` f
left join `tmdb-data-pipeline-497717.gold.movie_genres` mg
  on f.movie_key = mg.movie_key
group by mg.genre_name
order by receita_total desc;
```

### 17.4. Como a popularidade média varia ao longo do tempo?

```sql
select
  d.year,
  avg(f.popularity) as popularidade_media
from `tmdb-data-pipeline-497717.gold.ft_movies` f
left join `tmdb-data-pipeline-497717.gold.dm_date` d
  on f.release_date_key = d.date_key
group by d.year
order by d.year;
```

### 17.5. Quais empresas aparecem nos filmes de maior receita?

```sql
select
  m.title,
  c.company_name,
  f.revenue
from `tmdb-data-pipeline-497717.gold.ft_movies` f
left join `tmdb-data-pipeline-497717.gold.dm_movie` m
  on f.movie_key = m.movie_key
left join `tmdb-data-pipeline-497717.gold.movie_companies` mc
  on f.movie_key = mc.movie_key
left join `tmdb-data-pipeline-497717.gold.dm_company` c
  on mc.company_key = c.company_key
where c.company_name is not null
order by f.revenue desc
limit 20;
```

### 17.6. Quais idiomas aparecem com mais frequência?

```sql
select
  l.english_name,
  l.language_name,
  count(distinct ml.movie_key) as total_filmes
from `tmdb-data-pipeline-497717.gold.movie_languages` ml
left join `tmdb-data-pipeline-497717.gold.dm_language` l
  on ml.language_key = l.language_key
group by l.english_name, l.language_name
order by total_filmes desc;
```

### 17.7. Quais filmes têm mais reviews?

```sql
select
  m.title,
  count(r.review_key) as total_reviews
from `tmdb-data-pipeline-497717.gold.ft_movie_reviews` r
left join `tmdb-data-pipeline-497717.gold.dm_movie` m
  on r.movie_key = m.movie_key
group by m.title
order by total_reviews desc
limit 10;
```

### 17.8. Como a nota da TMDB se compara à nota média das reviews?

```sql
select
  m.title,
  f.vote_average as nota_tmdb,
  avg(r.author_rating) as nota_media_reviews,
  count(r.review_key) as total_reviews
from `tmdb-data-pipeline-497717.gold.ft_movies` f
left join `tmdb-data-pipeline-497717.gold.dm_movie` m
  on f.movie_key = m.movie_key
left join `tmdb-data-pipeline-497717.gold.ft_movie_reviews` r
  on f.movie_key = r.movie_key
where r.author_rating is not null
group by m.title, f.vote_average
order by total_reviews desc;
```

---

## 18. Decisões técnicas

### 18.1. Uso de Parquet na bronze

Os dados foram gravados em Parquet para facilitar leitura no BigQuery, reduzir volume e preservar estruturas aninhadas.

### 18.2. External tables

A bronze é lida por external tables para manter separação entre armazenamento bruto no GCS e transformação no BigQuery.

### 18.3. Silver como tabela

A silver foi materializada como tabela para consolidar os dados tratados, tipados e deduplicados.

### 18.4. Gold como view

A gold foi materializada como view para representar o modelo analítico final, sem duplicar desnecessariamente os dados tratados.

### 18.5. Separação de relações N:N

As relações entre filmes e gêneros, produtoras e idiomas foram separadas em tabelas próprias para preservar o grão correto da fato principal.

---

## 19. Limitações e melhorias futuras

Possíveis melhorias futuras:

- Incluir cast e crew;
- Incluir keywords;
- Incluir collections;
- Incluir watch providers;
- Criar processo incremental;
- Agendar execução com Cloud Composer, Airflow ou Cloud Run;
- Criar dashboard em ferramenta de BI;
- Implementar testes adicionais de integridade;
- Criar monitoramento de falhas de extração;
- Melhorar estratégia de retries e backoff.

---

## 20. Observações para avaliação

Este projeto demonstra:

- Organização em camadas bronze, silver e gold;
- Extração paginada via Python;
- Uso de variáveis de ambiente para credenciais;
- Gravação da bronze em GCS;
- Leitura da bronze via external tables;
- Transformações com dbt-core;
- Silver com tipagem e deduplicação;
- Gold com fato principal, dimensões e relações N:N;
- Consultas de validação analítica;
- Documentação mínima dos modelos.

Ponto principal da modelagem:

> A `ft_movies` possui uma linha por filme. As tabelas `movie_genres`, `movie_companies` e `movie_languages` representam relações muitos-para-muitos e foram separadas para evitar duplicidade e double counting nas análises.
