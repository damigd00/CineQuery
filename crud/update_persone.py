from pymongo import MongoClient

client = MongoClient("mongodb://localhost:27017/")
db = client["progetto_dms"]

# 3. UPDATE + COERENZA (OP5): Aggiunta di un film celebre in `persone` mantenendo:
#    - assenza di duplicati ($ne)
#    - limite massimo di 4 elementi ($slice: -4)
#    - coerenza con l'esistenza del film in `film`
id_film_target = "tt1375666"
id_persona_target = "nm0000138"

if db.film.count_documents({"_id": id_film_target}, limit=1) > 0:
    res_update = db.persone.update_one(
        {"_id": id_persona_target, "film_celebri_refs": {"$ne": id_film_target}},
        {
            "$push": {
                "film_celebri_refs": {
                    "$each": [id_film_target],
                    "$slice": -4,
                }
            }
        },
    )
    print("UPDATE (coerenza film_celebri_refs) - modified_count:", res_update.modified_count)
else:
    print(f"Film {id_film_target} non trovato in `film`: aggiornamento annullato.")