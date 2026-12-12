from pymongo import MongoClient

ORDINA_PER = "roi_percentuale"  # Seleziona tra "revenue" e "roi_percentuale" per ordinare
BUDGET_MINIMO = 10_000_000  # Soglia minima di budget speso


def main():
    client = MongoClient("mongodb://localhost:27017/")
    db = client["progetto_dms"]
    try:
        campo_ordinamento = "revenue" if ORDINA_PER == "revenue" else "roi_percentuale"
        pipeline = [
            {"$match": {"budget": {"$gte": BUDGET_MINIMO}, "revenue": {"$gte": 0}}},
            {
                "$lookup": {
                    "from": "film",
                    "localField": "imdb_id",
                    "foreignField": "_id",
                    "as": "film",
                }
            },
            {"$unwind": "$film"},
            {
                "$project": {
                    "_id": "$film._id",
                    "titolo": "$film.titolo",
                    "anno": "$film.anno",
                    "budget": 1,
                    "revenue": 1,
                    "roi_percentuale": {
                        "$multiply": [
                            {
                                "$divide": [
                                    {"$subtract": ["$revenue", "$budget"]},
                                    "$budget",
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
        for doc in db.finanze.aggregate(pipeline, allowDiskUse=True):
            print(doc)
    finally:
        client.close()


if __name__ == "__main__":
    main()