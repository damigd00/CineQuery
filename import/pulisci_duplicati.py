from pymongo import MongoClient, DeleteOne

# Alla prima esecuzione finanze e oscar sono ancora vuote, quindi il criterio
# di priorità sui film referenziati diventa attivo rilanciando lo script dopo gli import 5 e 6.
client = MongoClient("mongodb://localhost:27017/")
db = client["progetto_dms"]

id_finanze = set(db.finanze.distinct("imdb_id"))
id_oscar = {
    fid.strip()
    for doc in db.oscar.find({}, {"FilmId": 1, "_id": 0})
    if doc.get("FilmId")
    for fid in str(doc["FilmId"]).split("|")
}

pipeline = [
    {"$match": {"titolo": {"$ne": None}, "anno": {"$ne": None}}},
    {"$group": {
        "_id": {"titolo": "$titolo", "anno": "$anno"},
        "count": {"$sum": 1},
        "docs": {"$push": {
            "id": "$_id",
            "voti": {"$ifNull": ["$valutazioni.numero_voti", 0]},
            "cast_len": {"$size": {"$ifNull": ["$cast_e_crew", []]}}
        }}
    }},
    {"$match": {"count": {"$gt": 1}}}
]

operazioni_delete = []
ids_rimossi = []
for gruppo in db.film.aggregate(pipeline, allowDiskUse=True):
    docs_ordinati = sorted(
        gruppo["docs"],
        key=lambda d: (
            1 if (d["id"] in id_finanze or d["id"] in id_oscar) else 0,
            d["voti"],
            d["cast_len"]
        ),
        reverse=True
    )
    for da_rimuovere in docs_ordinati[1:]:
        operazioni_delete.append(DeleteOne({"_id": da_rimuovere["id"]}))
        ids_rimossi.append(da_rimuovere["id"])

if operazioni_delete:
    res = db.film.bulk_write(operazioni_delete, ordered=False)
    print(f"Rimossi {res.deleted_count} duplicati da 'film'.")
else:
    print("Nessun duplicato trovato in 'film'.")

if ids_rimossi:
    risultato_persone = db.persone.update_many(
        {"film_celebri_refs": {"$in": ids_rimossi}},
        {"$pull": {"film_celebri_refs": {"$in": ids_rimossi}}},
    )
    print(f"Aggiornati {risultato_persone.modified_count} documenti in 'persone' per rimuovere riferimenti pendenti.")