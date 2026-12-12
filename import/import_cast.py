import json
import pandas as pd
import numpy as np
from pymongo import MongoClient, UpdateOne
from dataset_paths import require_dataset_file


principals_file = require_dataset_file("title.principals.tsv")

# 1. Connessione al database
client = MongoClient("mongodb://localhost:27017/")
db = client["progetto_dms"]
collezione_film = db["film"]

print("Inizio elaborazione a blocchi di title.principals.tsv...")

def parse_personaggi(valore):
    if valore is None: return None
    try:
        lista = json.loads(valore)
        return lista if isinstance(lista, list) else [str(lista)]
    except (ValueError, TypeError):
        return [str(valore)]

# Prima del ciclo rimuove i crediti esistenti per rendere l'import idempotente.
collezione_film.update_many({}, {"$unset": {"cast_e_crew": ""}})
print("Rimosso il cast/crew esistente prima dell'import.")

chunk_size = 100000
contatore_righe = 0

# Leggiamo il file a blocchi
for chunk in pd.read_csv(principals_file, sep='\t', na_values='\\N', chunksize=chunk_size):
    
    # Filtriamo i NaN in modo sicuro
    chunk = chunk.replace({np.nan: None})
    
    operazioni_bulk = []
    
    # Raggruppiamo i dati per ID del film in modo da fare un solo aggiornamento per film
    film_raggruppati = chunk.groupby('tconst')
    
    for tconst, gruppo in film_raggruppati:
        cast_list = []
        
        # Creiamo la lista del cast/crew per questo specifico film
        for _, row in gruppo.iterrows():
            membro = {
                "id_persona": row['nconst'],
                "ruolo": row['category'],
                # Aggiungiamo il nome del personaggio solo se esiste
                "personaggio": parse_personaggi(row['characters']) if pd.notna(row['characters']) else None
            }
            cast_list.append(membro)
            
        # Prepariamo l'istruzione per il database
        # $push con $each inserisce tutti i membri nell'array 'cast_e_crew' del film
        operazioni_bulk.append(
            UpdateOne(
                {"_id": tconst}, # Cerca il film con questo ID
                {"$push": {"cast_e_crew": {"$each": cast_list}}} # Aggiungi l'array
            )
        )
        
    # Eseguiamo tutte le scritture del blocco in un colpo solo
    if operazioni_bulk:
        # ordered=False è molto più veloce: se un film non esiste (es. un episodio tv scartato prima), lo ignora e va avanti
        collezione_film.bulk_write(operazioni_bulk, ordered=False)
        
    contatore_righe += len(chunk)
    print(f"Elaborate e collegate {contatore_righe} righe di staff/cast...")

print("Collegamento Cast/Crew ai Film completato con successo!")