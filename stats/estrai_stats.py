import json
from pathlib import Path

from bson import json_util
from pymongo import MongoClient


COLLECTIONS = ("film", "persone", "finanze", "oscar")


def main() -> None:
    client = MongoClient("mongodb://localhost:27017/")
    db = client["progetto_dms"]
    output_file = Path(__file__).resolve().parent / "stats.json"

    try:
        result = {
            "database": db.command("dbStats"),
            "collections": {
                name: db.command("collStats", name)
                for name in COLLECTIONS
            },
        }
        output_file.write_text(
            json.dumps(result, default=json_util.default, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(f"Statistiche salvate in {output_file}")
    finally:
        client.close()


if __name__ == "__main__":
    main()
