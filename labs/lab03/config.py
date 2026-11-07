from pathlib import Path

VARIANT_NUMBER: int = 6
SUBJECT_AREA: str = "Облік подій поштової безпеки"
ITEM_NAME: str = "Спостереження пошти"
THRESHOLD: int = 10
BASE_DIR: Path = Path(__file__).resolve().parent
JSON_FILE_PATH: Path = BASE_DIR / "data" / "seed.json"
STATIC_DIR: Path = BASE_DIR / "static"
HTML_PATH: Path = STATIC_DIR / "index.html"
