from pymongo import MongoClient

VOTI_MINIMI = 10_000  # Soglia minima di voti; imposta a 0 per disattivare il filtro


def main():
    client = MongoClient("mongodb://localhost:27017/")
    db = client["progetto_dms"]
    try:
        filtro = {
            "generi": "Sci-Fi",
            "anno": {"$gte": 2010},
            "valutazioni.voto_medio": {"$gte": 7.5},
        }
        if VOTI_MINIMI > 0:
            filtro["valutazioni.numero_voti"] = {"$gte": VOTI_MINIMI}

        proiezione = {
            "_id": 1,
            "titolo": 1,
            "anno": 1,
            "generi": 1,
            "valutazioni.voto_medio": 1,
            "valutazioni.numero_voti": 1,
        }
        cursor = (
            db.film.find(filtro, proiezione)
            .sort([("valutazioni.voto_medio", -1), ("valutazioni.numero_voti", -1)])
            .limit(20)
        )
        for film in cursor:
            print(film)
    finally:
        client.close()


if __name__ == "__main__":
    main()