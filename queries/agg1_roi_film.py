from pymongo import MongoClient

ORDINA_PER = "roi_percentuale"  # Seleziona tra "revenue" e "roi_percentuale" per ordinare
BUDGET_MINIMO = 10_000_000  # Soglia minima di budget speso


def main():
    client = MongoClient("mongodb://localhost:27017/")
    db = client["progetto_dms"]
    try:
        campo_ordinamento = "revenue" if ORDINA_PER == "revenue" else "roi_percentuale"
        pipeline = [
            {
                "$lookup": {
                    "from": "finanze",
                    "localField": "_id",
                    "foreignField": "imdb_id",
                    "as": "dati_finanziari",
                }
            },
            {"$unwind": "$dati_finanziari"},
            {
                "$match": {
                    "dati_finanziari.budget": {"$gte": BUDGET_MINIMO},
                    "dati_finanziari.revenue": {"$gte": 0},
                }
            },
            {
                "$project": {
                    "_id": 1,
                    "titolo": 1,
                    "anno": 1,
                    "budget": "$dati_finanziari.budget",
                    "revenue": "$dati_finanziari.revenue",
                    "roi_percentuale": {
                        "$multiply": [
                            {
                                "$divide": [
                                    {
                                        "$subtract": [
                                            "$dati_finanziari.revenue",
                                            "$dati_finanziari.budget",
                                        ]
                                    },
                                    "$dati_finanziari.budget",
                                ]
                            },
                            100,
                        ]
                    },
                }
            },
            {"$sort": {campo_ordinamento: -1}},
            {"$limit": 20},
        ]
        for doc in db.film.aggregate(pipeline, allowDiskUse=True):
            print(doc)
    finally:
        client.close()


if __name__ == "__main__":
    main()