import sys
from dotenv import load_dotenv
from os import path
from pathlib import Path

from src.api import get_all_items, SEARCH_TERMS, SEARCH_TERMS_REVESTIMENTOS
from src.transform import transform_data as pd_transform
from src.charts import generate_charts
from src.outliers import escreve_outliers

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

# uv run main.py               -> argamassa colante (Atividade 5)
# uv run main.py revestimentos -> argamassa AC1/AC2/AC3, rejunte e espaçador (Exercício 4)
MODO = sys.argv[1] if len(sys.argv) > 1 else "argamassa"
if MODO not in ("argamassa", "revestimentos"):
    sys.exit("Modo inválido. Use: argamassa ou revestimentos")

OUTPUT_FOLDER = BASE_DIR / "output" if MODO == "argamassa" else BASE_DIR / "output" / MODO
OUTLIERS_FILE = BASE_DIR / "OUTLIERS.md" if MODO == "argamassa" else OUTPUT_FOLDER / "OUTLIERS.md"
TERMOS = SEARCH_TERMS if MODO == "argamassa" else SEARCH_TERMS_REVESTIMENTOS

RAW_DATA_FILE = OUTPUT_FOLDER / "bronze.csv"
DATA_FILE = OUTPUT_FOLDER / "silver.csv"

def get_raw_data():
    if path.exists(RAW_DATA_FILE):
        print(f"Raw data file {RAW_DATA_FILE} already exists. Skipping data retrieval.")

        return

    OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)
    response = get_all_items(termos=TERMOS)
    response.to_csv(RAW_DATA_FILE)

def transform_data():
    df = pd_transform(RAW_DATA_FILE, modo=MODO)
    df.to_csv(DATA_FILE, index=False)

def main():
    get_raw_data()
    transform_data()
    generate_charts(DATA_FILE, OUTPUT_FOLDER / "charts")
    escreve_outliers(DATA_FILE, OUTLIERS_FILE)


if __name__ == "__main__":
    main()
