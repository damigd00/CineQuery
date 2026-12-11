from pymongo import MongoClient

client = MongoClient("mongodb://localhost:27017/")
db = client["progetto_dms"]

# READ (OP1): Ricerca film per genere e anno con ordinamento per voto e proiezione mirata
film_top = list(
    db.film.find(
        {"generi": "Sci-Fi", "anno": {"$gte": 2010}},
        {"titolo": 1, "anno": 1, "valutazioni.voto_medio": 1},
    )
    .sort("valutazioni.voto_medio", -1)
    .limit(5)
)
print("READ (top Sci-Fi):", film_top)