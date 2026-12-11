from pathlib import Path


DATASET_DIR = Path(__file__).resolve().parents[1] / "dataset"


def require_dataset_file(filename: str) -> Path:
    path = DATASET_DIR / filename
    if not path.is_file():
        raise FileNotFoundError(
            f"Dataset file not found: {path}. See dataset/README.md for download instructions."
        )
    return path
