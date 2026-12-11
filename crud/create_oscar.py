from pymongo import MongoClient

client = MongoClient("mongodb://localhost:27017/")
db = client["progetto_dms"]

film_id = "tt1375666"
if db.film.find_one({"_id": film_id}, {"_id": 1}) is None:
    raise ValueError(
        f"Film {film_id} non trovato in `film`: fixture Oscar non inserita."
    )

# CREATE (OP6): Inserimento di un record di test, non di un premio storico
nuovo_oscar = {
    "Year": "TEST",
    "Category": "TEST CRUD",
    "Name": "Record di test",
    "Film": "Film di test",
    "FilmId": film_id,
}

res_create = db.oscar.update_one(
    {"Year": "TEST", "Category": "TEST CRUD", "FilmId": film_id},
    {"$setOnInsert": nuovo_oscar},
    upsert=True,
)
print("CREATE (upsert Oscar di test) - upserted_id:", res_create.upserted_id)