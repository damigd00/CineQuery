import json
from pathlib import Path
from pymongo import MongoClient, ASCENDING, DESCENDING

client = MongoClient("mongodb://localhost:27017/")
db = client["progetto_dms"]
OUT_DIR = Path(__file__).resolve().parent


def estrai_metriche(exp: dict) -> dict:
    stats = exp.get("executionStats", {})
    plan = stats.get("executionStages", {})

    def trova_stage(node: dict) -> str:
        if node.get("inputStage"):
            return f"{node.get('stage')} -> {trova_stage(node['inputStage'])}"
        if node.get("inputStages"):
            inner = [trova_stage(s) for s in node["inputStages"]]
            return f"{node.get('stage')} ({', '.join(inner)})"
        return node.get("stage", "UNKNOWN")

    return {
        "stage_chain": trova_stage(plan),
        "nReturned": stats.get("nReturned"),
        "keysExamined": stats.get("totalKeysExamined"),
        "docsExamined": stats.get("totalDocsExamined"),
        "executionTimeMillis": stats.get("executionTimeMillis"),
    }


def spiega_find(
    collection_name: str,
    filtro: dict,
    sort_spec: list[tuple[str, int]] | None = None,
    limit: int | None = None,
) -> dict:
    explain_doc = {
        "find": collection_name,
        "filter": filtro,
    }
    if sort_spec:
        explain_doc["sort"] = dict(sort_spec)
    if limit is not None:
        explain_doc["limit"] = limit

    return db.command(
        {
            "explain": explain_doc,
            "verbosity": "executionStats",
        }
    )


def rimuovi_indice_se_esiste(
    coll, keys: list[tuple[str, int]], index_name: str
) -> None:
    target = list(keys)
    for info in coll.list_indexes():
        if info["name"] != "_id_" and (
            info["name"] == index_name or list(info["key"].items()) == target
        ):
            coll.drop_index(info["name"])


def misura_test(
    nome_test: str,
    coll,
    keys: list[tuple[str, int]],
    index_name: str,
    filtro: dict,
    sort_spec: list[tuple[str, int]] | None = None,
    limit: int | None = None,
) -> None:
    rimuovi_indice_se_esiste(coll, keys, index_name)

    exp_prima = spiega_find(coll.name, filtro, sort_spec, limit)
    (OUT_DIR / f"{nome_test}_prima.json").write_text(json.dumps(exp_prima, indent=2, default=str))

    coll.create_index(keys, name=index_name)

    exp_dopo = spiega_find(coll.name, filtro, sort_spec, limit)
    (OUT_DIR / f"{nome_test}_dopo.json").write_text(json.dumps(exp_dopo, indent=2, default=str))

    print(f"\n=== {nome_test.upper()} ===")
    print("PRIMA:", estrai_metriche(exp_prima))
    print("DOPO :", estrai_metriche(exp_dopo))


def main() -> None:
    misura_test(
        nome_test="finanze_imdb_id",
        coll=db["finanze"],
        keys=[("imdb_id", ASCENDING)],
        index_name="idx_finanze_imdb_id",
        filtro={"imdb_id": "tt1375666"},
    )

    misura_test(
        nome_test="oscar_filmid",
        coll=db["oscar"],
        keys=[("FilmId", ASCENDING)],
        index_name="idx_oscar_filmid",
        filtro={"FilmId": "tt0105323"},
    )

    misura_test(
        nome_test="film_op1_esr",
        coll=db["film"],
        keys=[
            ("generi", ASCENDING),
            ("valutazioni.voto_medio", DESCENDING),
            ("valutazioni.numero_voti", DESCENDING),
            ("anno", ASCENDING),
        ],
        index_name="idx_film_genere_voto_anno",
        filtro={
            "generi": "Sci-Fi",
            "anno": {"$gte": 2010},
            "valutazioni.voto_medio": {"$gte": 7.5},
            "valutazioni.numero_voti": {"$gte": 10_000},
        },
        sort_spec=[
            ("valutazioni.voto_medio", DESCENDING),
            ("valutazioni.numero_voti", DESCENDING),
        ],
        limit=20,
    )

    misura_test(
        nome_test="persone_nome",
        coll=db["persone"],
        keys=[("nome", ASCENDING)],
        index_name="idx_persone_nome",
        filtro={
            "nome": {
                "$gte": "Christopher Nolan",
                "$lt": "Christopher Nolan" + "\U0010FFFF",
            }
        },
    )

    misura_test(
        nome_test="film_cast_persona",
        coll=db["film"],
        keys=[
            ("cast_e_crew.id_persona", ASCENDING),
            ("cast_e_crew.ruolo", ASCENDING),
        ],
        index_name="idx_film_cast_persona_ruolo",
        filtro={
            "cast_e_crew": {
                "$elemMatch": {
                    "id_persona": "nm0634240",
                    "ruolo": "director",
                }
            }
        },
        sort_spec=[("anno", DESCENDING)],
        limit=20,
    )


if __name__ == "__main__":
    main()