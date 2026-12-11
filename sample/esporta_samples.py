from pathlib import Path

from bson import json_util
from pymongo import MongoClient


COLLECTIONS = ("film", "persone", "finanze", "oscar")
SAMPLE_SIZE = 1000


def main() -> None:
    client = MongoClient("mongodb://localhost:27017/")
    db = client["progetto_dms"]
    output_dir = Path(__file__).resolve().parent

    try:
        for collection_name in COLLECTIONS:
            documents = list(
                db[collection_name].aggregate(
                    [{"$sample": {"size": SAMPLE_SIZE}}]
                )
            )
            output_file = output_dir / f"{collection_name}.json"
            output_file.write_text(
                json_util.dumps(documents, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            print(f"Esportati {len(documents)} documenti in {output_file}")
    finally:
        client.close()


if __name__ == "__main__":
    main()
