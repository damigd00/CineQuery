import pandas as pd
import numpy as np
from pymongo import MongoClient
from dataset_paths import require_dataset_file


people_file = require_dataset_file("name.basics.tsv")

# 1. Connessione al database
client = MongoClient("mongodb://localhost:27017/")
db = client["progetto_dms"]
collezione_persone = db["persone"]

# Svuotiamo per evitare duplicati in caso di riavvii
collezione_persone.delete_many({})
print("Collezione 'persone' pulita. Pronto per l'importazione.")

# 2. Elaborazione a blocchi di name.basics
chunk_size = 100000
contatore = 0
print("Inizio elaborazione a blocchi di name.basics.tsv...")

for chunk in pd.read_csv(people_file, sep='\t', na_values='\\N', chunksize=chunk_size):
    
    # Sostituiamo i valori mancanti con None per MongoDB
    chunk = chunk.replace({np.nan: None})
    
    documenti_json = []
    for _, row in chunk.iterrows():
        
        # Uso di pd.notna() per controllare i valori mancanti in modo sicuro
        professioni = row['primaryProfession'].split(',') if pd.notna(row['primaryProfession']) else []
        film_celebri = row['knownForTitles'].split(',') if pd.notna(row['knownForTitles']) else []
        
        doc = {
            "_id": row['nconst'], 
            "nome": row['primaryName'],
            "anno_nascita": int(float(row['birthYear'])) if pd.notna(row['birthYear']) else None,
            "anno_morte": int(float(row['deathYear'])) if pd.notna(row['deathYear']) else None,
            "professioni": professioni,
            "film_celebri_refs": film_celebri
        }
        
        documenti_json.append(doc)
        
    # Inserimento a blocchi in MongoDB
    if documenti_json:
        collezione_persone.insert_many(documenti_json)
        contatore += len(documenti_json)
        print(f"Caricate {contatore} persone nel database...")

print("Importazione massiva di 'persone' completata con successo!")