from pymongo import MongoClient

client = MongoClient("mongodb://localhost:27017/")
db = client["progetto_dms"]

imdb_id = "tt1375666"
if db.film.find_one({"_id": imdb_id}, {"_id": 1}) is None:
    raise ValueError(
        f"Film {imdb_id} non trovato in `film`: aggiornamento finanziario annullato."
    )

# UPDATE FINANZE (OP5): Aggiornamento idempotente dei dati economici
res_fin = db.finanze.update_one(
    {"imdb_id": imdb_id},
    {"$set": {"budget": 160000000, "revenue": 839030630}},
    upsert=True,
)
print("UPDATE (upsert finanze) - matched:", res_fin.matched_count, "| upserted_id:", res_fin.upserted_id)