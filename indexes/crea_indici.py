from pymongo import MongoClient, ASCENDING, DESCENDING

client = MongoClient("mongodb://localhost:27017/")
db = client["progetto_dms"]


def assicura_indice(coll, keys: list[tuple[str, int]], name: str) -> None:
    target = list(keys)
    for info in coll.list_indexes():
        if info["name"] == "_id_":
            continue
        existing = list(info["key"].items())
        if info["name"] == name:
            if existing == target:
                return
            coll.drop_index(info["name"])
        elif existing == target:
            coll.drop_index(info["name"])
    coll.create_index(keys, name=name)


def main() -> None:
    # 1. Indice su finanze.imdb_id (OP3, OP4, OP5 e $lookup)
    assicura_indice(db["finanze"], [("imdb_id", ASCENDING)], "idx_finanze_imdb_id")

    # 2. Indice su oscar.FilmId (OP4 e $lookup)
    assicura_indice(db["oscar"], [("FilmId", ASCENDING)], "idx_oscar_filmid")

    # 3. Indice composto ESR su film (OP1: Equality -> Sort -> Range)
    assicura_indice(
        db["film"],
        [
            ("generi", ASCENDING),
            ("valutazioni.voto_medio", DESCENDING),
            ("valutazioni.numero_voti", DESCENDING),
            ("anno", ASCENDING),
        ],
        "idx_film_genere_voto_anno",
    )

    # 4. Indice su persone.nome (OP2)
    assicura_indice(db["persone"], [("nome", ASCENDING)], "idx_persone_nome")

    # 5. Indice multikey su cast/crew (OP2)
    assicura_indice(
        db["film"],
        [
            ("cast_e_crew.id_persona", ASCENDING),
            ("cast_e_crew.ruolo", ASCENDING),
        ],
        "idx_film_cast_persona_ruolo",
    )

    print("Indici creati/verificati con successo.")


if __name__ == "__main__":
    main()