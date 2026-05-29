import argparse
import os
from pathlib import Path

from dotenv import load_dotenv
from google.cloud import storage


load_dotenv()


LOCAL_BRONZE_DIR = Path("data/local_output")

VALID_ENTITIES = {
    "genres",
    "movies",
    "movie_details",
    "movie_reviews",
}


def get_required_env(name: str) -> str:
    value = os.getenv(name)

    if not value:
        raise ValueError(f"A variável {name} não foi encontrada no arquivo .env")

    return value


def get_files_to_upload(entity: str | None = None) -> list[Path]:
    if not LOCAL_BRONZE_DIR.exists():
        raise FileNotFoundError(
            f"Pasta local não encontrada: {LOCAL_BRONZE_DIR}. "
            "Execute primeiro os scripts de extração."
        )

    files = []

    if entity:
        if entity not in VALID_ENTITIES:
            raise ValueError(
                f"Entidade inválida: {entity}. "
                f"Use uma destas: {', '.join(sorted(VALID_ENTITIES))}"
            )

        search_dir = LOCAL_BRONZE_DIR / entity
        files = list(search_dir.glob("extraction_date=*/*.parquet"))
    else:
        for valid_entity in VALID_ENTITIES:
            search_dir = LOCAL_BRONZE_DIR / valid_entity
            files.extend(search_dir.glob("extraction_date=*/*.parquet"))

    files = sorted(files)

    if not files:
        raise FileNotFoundError(
            "Nenhum arquivo Parquet encontrado para upload. "
            "Verifique se as extrações foram executadas."
        )

    return files


def build_blob_name(local_file: Path) -> str:
    """
    Converte:
    data/local_output/movies/extraction_date=2026-05-26/discover_movie_page_001.parquet

    Em:
    movies/extraction_date=2026-05-26/discover_movie_page_001.parquet
    """

    relative_path = local_file.relative_to(LOCAL_BRONZE_DIR)

    return str(relative_path).replace("\\", "/")


def upload_file_to_gcs(
    client: storage.Client,
    bucket_name: str,
    local_file: Path,
    blob_name: str,
    dry_run: bool = False,
) -> None:
    if dry_run:
        print(f"[DRY-RUN] {local_file} -> gs://{bucket_name}/{blob_name}")
        return

    bucket = client.bucket(bucket_name)
    blob = bucket.blob(blob_name)

    blob.upload_from_filename(str(local_file))

    print(f"Upload concluído: {local_file} -> gs://{bucket_name}/{blob_name}")


def upload_bronze_to_gcs(entity: str | None = None, dry_run: bool = False) -> None:
    project_id = get_required_env("GCP_PROJECT_ID")
    bucket_name = get_required_env("GCS_BUCKET_NAME")

    credentials_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")

    if credentials_path:
        credentials_file = Path(credentials_path)

        if not credentials_file.exists():
            raise FileNotFoundError(
                f"Arquivo de credenciais não encontrado: {credentials_file}"
            )

    files = get_files_to_upload(entity=entity)

    print("Iniciando upload da bronze para o GCS")
    print(f"Projeto GCP: {project_id}")
    print(f"Bucket: {bucket_name}")
    print(f"Total de arquivos encontrados: {len(files)}")
    print(f"Modo dry-run: {dry_run}")
    print("")

    client = storage.Client(project=project_id)

    for local_file in files:
        blob_name = build_blob_name(local_file)

        upload_file_to_gcs(
            client=client,
            bucket_name=bucket_name,
            local_file=local_file,
            blob_name=blob_name,
            dry_run=dry_run,
        )

    print("")
    print("Processo finalizado.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--entity",
        type=str,
        default=None,
        help="Entidade opcional para upload: genres, movies, movie_details ou movie_reviews",
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Mostra os arquivos que seriam enviados, sem fazer upload.",
    )

    args = parser.parse_args()

    upload_bronze_to_gcs(
        entity=args.entity,
        dry_run=args.dry_run,
    )