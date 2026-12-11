import re

import pandas as pd
from pymongo import MongoClient
from dataset_paths import require_dataset_file


oscar_file = require_dataset_file("full_data.csv")
df_oscar = pd.read_csv(oscar_file, sep=None, engine="python", on_bad_lines="skip")

df_vincitori = df_oscar[df_oscar["Winner"].eq(True)].copy()
df_vincitori = df_vincitori[
    df_vincitori["FilmId"].map(
        lambda value: isinstance(value, str)
        and re.fullmatch(r"tt\d+", value) is not None
    )
]

client = MongoClient("mongodb://localhost:27017/")
db = client["progetto_dms"]
collezione_oscar = db["oscar"]

film_ids = df_vincitori["FilmId"].drop_duplicates().tolist()
film_ids_catalogo = set(db.film.distinct("_id", {"_id": {"$in": film_ids}}))
df_vincitori = df_vincitori[df_vincitori["FilmId"].isin(film_ids_catalogo)]

if df_vincitori.empty:
    raise ValueError(
        "Nessun vincitore Oscar con un singolo FilmId IMDb presente in `film`; "
        "la collezione `oscar` non è stata modificata."
    )

documenti = []
for record in df_vincitori[["Year", "Category", "Name", "Film", "FilmId"]].to_dict(
    "records"
):
    documenti.append(
        {key: None if pd.isna(value) else value for key, value in record.items()}
    )

for documento in documenti:
    for campo in ("Year", "Category", "Name", "Film"):
        if documento[campo] is not None and not isinstance(documento[campo], str):
            raise TypeError(
                f"Il campo Oscar `{campo}` deve essere una stringa o null; "
                "la collezione non è stata modificata."
            )
    if re.fullmatch(r"tt\d+", documento["FilmId"]) is None:
        raise ValueError(
            "Trovato un FilmId Oscar non valido; la collezione non è stata modificata."
        )

collezione_oscar.delete_many({})
collezione_oscar.insert_many(documenti)
collezione_oscar.create_index([("FilmId", 1)], name="idx_oscar_filmid")
print(
    f"Importati {len(documenti)} vincitori Oscar con FilmId valido "
    "e presente nella collezione `film`."
)