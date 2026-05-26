import os
import time
import requests
from dotenv import load_dotenv

load_dotenv()

BASE_URL = "https://api.themoviedb.org/3"

TMDB_API_TOKEN = os.getenv("TMDB_API_TOKEN")
TMDB_API_KEY = os.getenv("TMDB_API_KEY")
TMDB_LANGUAGE = os.getenv("TMDB_LANGUAGE", "pt-BR")


if not TMDB_API_TOKEN and not TMDB_API_KEY:
    raise ValueError(
        "Nenhuma credencial da TMDB encontrada. "
        "Informe TMDB_API_TOKEN ou TMDB_API_KEY no arquivo .env"
    )


def tmdb_get(endpoint: str, params: dict | None = None, max_retries: int = 3) -> dict:
    """
    Faz uma requisição GET para a API da TMDB.
    Aceita tanto API Read Access Token quanto API Key v3.
    """

    if params is None:
        params = {}

    params.setdefault("language", TMDB_LANGUAGE)

    headers = {
        "accept": "application/json",
    }

    if TMDB_API_TOKEN:
        clean_token = TMDB_API_TOKEN.replace("Bearer ", "").strip()
        headers["Authorization"] = f"Bearer {clean_token}"
    else:
        params["api_key"] = TMDB_API_KEY

    url = f"{BASE_URL}{endpoint}"

    for attempt in range(1, max_retries + 1):
        response = requests.get(url, headers=headers, params=params, timeout=30)

        if response.status_code == 200:
            time.sleep(0.25)
            return response.json()

        if response.status_code == 429:
            retry_after = int(response.headers.get("Retry-After", 5))
            print(f"Rate limit atingido. Aguardando {retry_after} segundos...")
            time.sleep(retry_after)
            continue

        print(
            f"Tentativa {attempt}/{max_retries} falhou. "
            f"Endpoint: {endpoint}. "
            f"Status: {response.status_code}"
        )

        time.sleep(2 ** attempt)

    raise Exception(
        f"Erro ao chamar endpoint {endpoint}. "
        f"Status final: {response.status_code}. "
        f"Resposta: {response.text}"
    )