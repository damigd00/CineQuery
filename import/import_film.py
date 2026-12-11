import pandas as pd
import numpy as np
from pymongo import MongoClient
from dataset_paths import require_dataset_file


ratings_file = require_dataset_file("title.ratings.tsv")
basics_file = require_dataset_file("title.basics.tsv")

# 1. Connessione al database
client = MongoClient("mongodb://localhost:27017/")
db = client["progetto_dms"]
collezione_film = db["film"]

collezione_film.delete_many({})
print("Database pulito. Pronto per l'importazione.")

# 2. Caricamento Ratings in memoria
print("Caricamento ratings in memoria...")
df_ratings = pd.read_csv(ratings_file, sep='\t', na_values='\\N')
df_ratings = df_ratings.set_index('tconst')
print(f"Caricati {len(df_ratings)} voti.")

# 3. Elaborazione a blocchi (Chunking) di Basics
chunk_size = 100000
contatore = 0
print("Inizio elaborazione a blocchi di title.basics...")

for chunk in pd.read_csv(basics_file, sep='\t', na_values='\\N', chunksize=chunk_size):
    
    chunk = chunk[chunk['titleType'] == 'movie']
    chunk = chunk[['tconst', 'primaryTitle', 'startYear', 'runtimeMinutes', 'genres']]
    chunk = chunk.join(df_ratings, on='tconst')
    
    documenti_json = []
    for _, row in chunk.iterrows():
        lista_generi = row['genres'].split(',') if pd.notna(row['genres']) else []
        
        # 1. Costruiamo il documento base SENZA la chiave "valutazioni"
        doc = {
            "_id": row['tconst'],
            "titolo": row['primaryTitle'],
            "anno": int(float(row['startYear'])) if pd.notna(row['startYear']) else None,
            "durata": int(float(row['runtimeMinutes'])) if pd.notna(row['runtimeMinutes']) else None,
            "generi": lista_generi
        }
        
        # 2. Aggiungiamo la chiave "valutazioni" SOLO se ci sono effettivamente i voti
        if pd.notna(row['averageRating']):
            doc["valutazioni"] = {
                "voto_medio": float(row['averageRating']),
                "numero_voti": int(row['numVotes'])
            }
        # Nota: Non c'è nessun "else". Se non ci sono voti, il campo semplicemente non viene creato.
            
        documenti_json.append(doc)
        
    if documenti_json:
        collezione_film.insert_many(documenti_json)
        contatore += len(documenti_json)
        print(f"Caricati {contatore} film nel database...")

print("Importazione massiva completata con successo!")