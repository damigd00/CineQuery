from pymongo import MongoClient

BUDGET_MINIMO = 100_000_000  # Soglia minima di budget per considerare spese rilevanti


def main():
    client = MongoClient("mongodb://localhost:27017/")
    db = client["progetto_dms"]
    try:
        filtro = {
            "budget": {"$gte": BUDGET_MINIMO},
            "revenue": {"$gte": 0},
            "$expr": {"$lt": ["$revenue", "$budget"]},
        }
        proiezione = {"_id": 0, "imdb_id": 1, "budget": 1, "revenue": 1}
        records = list(db.finanze.find(filtro, proiezione).sort("revenue", 1).limit(30))

        # Recupera i titoli da "film" per gli imdb_id estratti
        ids_film = [r["imdb_id"] for r in records]
        film_docs = db.film.find(
            {"_id": {"$in": ids_film}},
            {"_id": 1, "titolo": 1, "anno": 1},
        )
        mappa_film = {f["_id"]: f for f in film_docs}

        for record in records:
            info = mappa_film.get(record["imdb_id"], {})
            perdita = record["budget"] - record["revenue"]
            print(
                {
                    "imdb_id": record["imdb_id"],
                    "titolo": info.get("titolo", "Titolo non disponibile"),
                    "anno": info.get("anno"),
                    "budget": record["budget"],
                    "revenue": record["revenue"],
                    "perdita_lorda": perdita,
                }
            )
    finally:
        client.close()


if __name__ == "__main__":
    main()