from pymongo import MongoClient

NOME_PERSONA = "Christopher Nolan"  # inizio del nome (case-sensitive)
RUOLO = "director"  # Imposta "actor" o "director" per filtrare il ruolo, oppure None per tutti


def main():
    client = MongoClient("mongodb://localhost:27017/")
    db = client["progetto_dms"]
    try:
        # 1. Cerca gli _id delle persone che corrispondono all'inizio del nome
        filtro_nome = {
            "nome": {
                "$gte": NOME_PERSONA,
                "$lt": NOME_PERSONA + "\U0010FFFF",
            }
        }
        persone_trovate = list(db.persone.find(filtro_nome, {"_id": 1, "nome": 1}))

        if not persone_trovate:
            print(f"Nessuna persona trovata con nome contenente '{NOME_PERSONA}'.")
            return

        ids_persone = [p["_id"] for p in persone_trovate]
        print("Persone trovate:", [(p["_id"], p.get("nome")) for p in persone_trovate])

        # 2. Cerca i film in cui compaiono quegli id_persona in cast_e_crew
        elem_cond = {"id_persona": {"$in": ids_persone}}
        if RUOLO:
            elem_cond["ruolo"] = RUOLO

        filtro = {"cast_e_crew": {"$elemMatch": elem_cond}}
        proiezione = {
            "_id": 1,
            "titolo": 1,
            "anno": 1,
            "valutazioni.voto_medio": 1,
            "cast_e_crew.$": 1,
        }
        cursor = (
            db.film.find(filtro, proiezione)
            .sort([("anno", -1), ("valutazioni.voto_medio", -1)])
            .limit(20)
        )
        for film in cursor:
            print(film)
    finally:
        client.close()


if __name__ == "__main__":
    main()