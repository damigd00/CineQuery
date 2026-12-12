from pymongo import MongoClient

RUOLI = ["actor", "actress"]  # Usa ["director"] per i registi
ORDINA_PER = "ricavi_totali"  # Usa "ricavi_totali" o "roi_portafoglio_percentuale"
BUDGET_MINIMO = 100_000_000  # Soglia minima di budget per considerare spese rilevanti


def main():
    client = MongoClient("mongodb://localhost:27017/")
    db = client["progetto_dms"]
    try:
        sort_field = (
            "ricavi_totali"
            if ORDINA_PER == "ricavi_totali"
            else "roi_portafoglio_percentuale"
        )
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
            {"$unwind": "$film.cast_e_crew"},
            {"$match": {"film.cast_e_crew.ruolo": {"$in": RUOLI}}},
            {"$group": {"_id": {"persona": "$film.cast_e_crew.id_persona", "film": "$imdb_id"}, "titolo": {"$first": "$film.titolo"}, "budget": {"$first": "$budget"}, "revenue": {"$first": "$revenue"}}},
            {
                "$group": {
                    "_id": "$_id.persona",
                    "film_considerati": {"$sum": 1},
                    "titoli_film": {"$addToSet": "$titolo"},
                    "budget_totale": {"$sum": "$budget"},
                    "ricavi_totali": {"$sum": "$revenue"},
                }
            },
            {
                "$project": {
                    "film_considerati": 1,
                    "titoli_film": 1,
                    "budget_totale": 1,
                    "ricavi_totali": 1,
                    "roi_portafoglio_percentuale": {
                        "$multiply": [
                            {
                                "$divide": [
                                    {"$subtract": ["$ricavi_totali", "$budget_totale"]},
                                    "$budget_totale",
                                ]
                            },
                            100,
                        ]
                    },
                }
            },
            {
                "$lookup": {
                    "from": "persone",
                    "localField": "_id",
                    "foreignField": "_id",
                    "as": "persona",
                }
            },
            {"$unwind": {"path": "$persona", "preserveNullAndEmptyArrays": True}},
            {
                "$project": {
                    "_id": 1,
                    "nome": {"$ifNull": ["$persona.nome", "Nome non disponibile"]},
                    "ruolo": {"$literal": "/".join(RUOLI)},
                    "film_considerati": 1,
                    "titoli_film": 1,
                    "budget_totale": 1,
                    "ricavi_totali": 1,
                    "roi_portafoglio_percentuale": 1,
                }
            },
            {"$sort": {sort_field: -1}},
            {"$limit": 20},
        ]
        for doc in db.finanze.aggregate(pipeline, allowDiskUse=True):
            print(doc)
    finally:
        client.close()


if __name__ == "__main__":
    main()