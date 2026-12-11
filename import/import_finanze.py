import pandas as pd
from pymongo import MongoClient
import time
from dataset_paths import require_dataset_file


file_csv = require_dataset_file("TMDB_all_movies.csv")

client = MongoClient("mongodb://localhost:27017/")
db = client["progetto_dms"]
collezione_finanze = db["finanze"]

dimensione_blocco = 50000
documenti = []
contatore_candidati = 0
contatore_orfani = 0
inizio = time.time()

print("Inizio estrazione a blocchi e verifica dei riferimenti a `film`...")

for chunk in pd.read_csv(file_csv, chunksize=dimensione_blocco, low_memory=False):
    colonne_richieste = ["imdb_id", "budget", "revenue"]
    if not all(col in chunk.columns for col in colonne_richieste):
        raise ValueError(
            "Il CSV TMDB deve contenere le colonne "
            f"{colonne_richieste}; trovate: {list(chunk.columns)}. "
            "La collezione `finanze` non è stata modificata."
        )

    df_chunk = chunk[colonne_richieste].copy()
    df_chunk["imdb_id"] = df_chunk["imdb_id"].astype("string").str.strip()
    df_chunk = df_chunk[df_chunk["imdb_id"].str.fullmatch(r"tt\d+", na=False)]
    df_chunk["budget"] = pd.to_numeric(df_chunk["budget"], errors="coerce").fillna(0)
    df_chunk["revenue"] = pd.to_numeric(df_chunk["revenue"], errors="coerce").fillna(0)

    df_valido = df_chunk[(df_chunk["budget"] > 0) & (df_chunk["revenue"] > 0)]
    if df_valido.empty:
        continue

    contatore_candidati += len(df_valido)
    film_ids = df_valido["imdb_id"].drop_duplicates().tolist()
    film_ids_catalogo = set(db.film.distinct("_id", {"_id": {"$in": film_ids}}))
    df_collegato = df_valido[df_valido["imdb_id"].isin(film_ids_catalogo)]
    contatore_orfani += len(df_valido) - len(df_collegato)
    documenti.extend(df_collegato.to_dict("records"))

if not documenti:
    raise ValueError(
        "Nessun record finanziario con budget e ricavo positivi riferito a un "
        "film in `film`; la collezione `finanze` non è stata modificata."
    )

collezione_finanze.delete_many({})
collezione_finanze.insert_many(documenti)

fine = time.time()
print(f"\nPipeline completata in {round(fine - inizio, 2)} secondi.")
print(f"Record finanziari candidati: {contatore_candidati}")
print(f"Record esclusi perché senza film corrispondente: {contatore_orfani}")
print(f"Record finanziari collegati importati: {len(documenti)}")