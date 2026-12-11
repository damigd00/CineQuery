from pymongo import MongoClient

RUOLO = "actor"  # Usa "director" per i registi o "actor" per gli attori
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
            {"$unwind": "$cast_e_crew"},
            {"$match": {"cast_e_crew.ruolo": RUOLO}},
            # Deduplica la coppia (persona, film) mantenendo il titolo del film.
            {
                "$group": {
                    "_id": {"persona": "$cast_e_crew.id_persona", "film": "$_id"},
                    "titolo": {"$first": "$titolo"},
                }
            },
            {
                "$lookup": {
                    "from": "finanze",
                    "localField": "_id.film",
                    "foreignField": "imdb_id",
                    "as": "finanze",
                }
            },
            {"$unwind": "$finanze"},
            {
                "$match": {
                    "finanze.budget": {"$gte": BUDGET_MINIMO},
                    "finanze.revenue": {"$gte": 0},
                }
            },
            {
                "$group": {
                    "_id": "$_id.persona",
                    "film_considerati": {"$sum": 1},
                    "titoli_film": {"$addToSet": "$titolo"},
                    "budget_totale": {"$sum": "$finanze.budget"},
                    "ricavi_totali": {"$sum": "$finanze.revenue"},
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
                    "ruolo": {"$literal": RUOLO},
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
        for doc in db.film.aggregate(pipeline, allowDiskUse=True):
            print(doc)
    finally:
        client.close()


if __name__ == "__main__":
    main()