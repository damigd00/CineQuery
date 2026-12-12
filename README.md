# CineQuery - Database MongoDB

Progetto MongoDB per analizzare catalogo, cast e crew, dati economici e premi Oscar di film e persone.

## Requisiti

- MongoDB su `mongodb://localhost:27017`
- Python 3.10 o superiore
- Pacchetti Python:
  - `pymongo`
  - `pandas`
  - `numpy`

Installazione delle dipendenze:

```bash
python3 -m pip install -r requirements.txt
```

## Struttura

```text
dataset/      Istruzioni per scaricare i dataset (i dati grezzi non sono versionati)
import/       Importazione e pulizia dei dati
schema/       Validatori JSON Schema
crud/         Operazioni di inserimento, lettura, aggiornamento e cancellazione
indexes/      Creazione degli indici
explain/      Misurazioni executionStats prima e dopo gli indici
stats/        Statistiche del database e delle collezioni
queries/      Query e pipeline di aggregation
sample/       Campioni da 1000 documenti per collezione
RELAZIONE.md  Relazione del progetto
```

## Dataset

I dataset grezzi non saranno caricati su GitHub. Chi clona o scarica il progetto deve scaricare autonomamente i sei file elencati qui sotto e inserirli nella cartella `dataset/` (creandola se non esiste). Le istruzioni per il download sono in [dataset/README.md](dataset/README.md).

| File | Fonte | Contenuto e note |
|---|---|---|
| `title.basics.tsv` | [IMDb Non-Commercial Datasets](https://developer.imdb.com/non-commercial-datasets/), distribuiti da [datasets.imdbws.com](https://datasets.imdbws.com/) | Tipologia, titolo, anno, durata e generi. |
| `title.ratings.tsv` | IMDb, stessa fonte | Voto medio e numero di voti; unito ai film tramite `tconst`. |
| `name.basics.tsv` | IMDb, stessa fonte | Anagrafica, professioni e titoli noti delle persone. |
| `title.principals.tsv` | IMDb, stessa fonte | Crediti principali di cast e crew, collegati con `tconst` e `nconst`. |
| `TMDB_all_movies.csv` | Kaggle: [The Ultimate 1Million Movies Dataset (TMDB + IMDb)](https://www.kaggle.com/datasets/alanvourch/tmdb-movies-daily-updates), di Alan Vourc'h | Contiene i dati TMDB e campi IMDb; lo script usa `imdb_id`, `budget` e `revenue`. Il dataset Kaggle è aggiornato quotidianamente. |
| `full_data.csv` | Kaggle: [The Oscar Award, 1927–2026](https://www.kaggle.com/datasets/unanimad/the-oscar-award), versione 13 | La pagina indica che `full_data.csv` deriva da [DLu/oscar_data](https://github.com/DLu/oscar_data), che documenta dati raccolti dal database ufficiale Academy Awards e arricchiti con identificativi IMDb. |

IMDb dichiara che i file sono aggiornati quotidianamente e ne consente l'uso personale/non commerciale secondo i propri termini. La pagina Kaggle TMDB indica licenza Apache 2.0; quella Oscar indica CC0. Per la consegna fanno fede anche i termini delle fonti upstream.

I file IMDb presenti sono snapshot locali (timestamp filesystem: 30/10/2026); il CSV TMDB riporta timestamp locale 12/11/2026. Non è stato conservato un numero di versione Kaggle per lo snapshot TMDB. Per questo motivo i dati non sono necessariamente identici alle versioni online correnti, che possono essere state aggiornate.

Gli script di importazione risolvono i file dati nella cartella `dataset/` del progetto, indipendentemente dalla directory corrente. Per i comandi seguenti, posizionarsi comunque nella root del progetto.

Prima di avviare gli import, verificare che tutti e sei i file siano in `dataset/`. Gli script controllano la presenza dei file necessari prima di modificare le collezioni MongoDB. I dataset richiedono diversi GB di spazio libero.

## Avvio da zero

Avviare MongoDB e posizionarsi nella directory del progetto:

```bash
cd /percorso/del/progetto
```

### 1. Importare il catalogo film

```bash
python3 import/import_film.py
```

Lo script cancella la collezione `film`, legge i dati in blocchi da `title.basics.tsv` e li collega alle valutazioni di `title.ratings.tsv`.

### 2. Importare le persone

```bash
python3 import/import_persone.py
```

Lo script cancella la collezione `persone` e importa anagrafica, professioni e riferimenti ai titoli noti.

### 3. Collegare cast e crew ai film

```bash
python3 import/import_cast.py
```

Lo script aggiunge a ogni film presente in `film` i membri di cast e crew estratti da `title.principals.tsv`.

Nota: lo script usa `$unset` sull'intero array `cast_e_crew` prima di elaborare i blocchi, poi aggiunge i crediti con `$push`; una nuova esecuzione completa non duplica il cast.

### 4. Rimuovere eventuali duplicati dei film

```bash
python3 import/pulisci_duplicati.py
```

Eseguire dopo il caricamento del cast e prima di importare finanze e Oscar: la prima esecuzione trova entrambe le collezioni vuote, quindi il criterio di priorità sui film referenziati non è ancora attivo. Per ogni gruppo con stesso titolo e anno, lo script privilegia prima i record già referenziati da `finanze` o `oscar` e poi quelli con più voti e cast più completo. Rilanciare lo script dopo gli import 5 e 6 attiva pienamente il criterio sui riferimenti; in ogni caso rimuove anche i riferimenti pendenti nei documenti `persone`.

### 5. Importare i dati finanziari

```bash
python3 import/import_finanze.py
```

Eseguire dopo aver importato `film`. Lo script legge `TMDB_all_movies.csv` a blocchi, mantiene i record con `budget` e `revenue` positivi e un `imdb_id` valido presente in `film`; prepara i dati prima di sostituire la collezione, così un import vuoto o un CSV non valido non cancella i record esistenti.

### 6. Importare i dati Oscar

```bash
python3 import/import_oscar.py
```

Lo script importa solo i vincitori con un singolo `FilmId` IMDb valido già presente nella collezione `film`. Esclude candidature, ID multipli/non validi e premi senza un film corrispondente; costruisce i documenti prima di svuotare la collection, così un import senza corrispondenze non cancella i dati esistenti.

### 7. Applicare i validatori

```bash
python3 schema/applica_validatori.py
```

Lo script applica i validatori `$jsonSchema` alle collezioni `film`, `persone`, `finanze` e `oscar`. Il programma termina mostrando il test di un documento `film` rifiutato.

### 8. Creare gli indici

```bash
python3 indexes/crea_indici.py
```

Gli indici creati sono:

- `finanze.imdb_id`;
- `oscar.FilmId`;
- indice composto ESR su `film`: `generi`, `valutazioni.voto_medio`, `valutazioni.numero_voti`, `anno`;
- `persone.nome`;
- indice multikey su `film`: `cast_e_crew.id_persona`, `cast_e_crew.ruolo`.

## Misurare gli indici

Prima di eseguire la misurazione, assicurarsi che gli indici siano stati creati in precedenza oppure verificati con:

```bash
python3 indexes/crea_indici.py
```

Quindi eseguire:

```bash
python3 explain/misura_explain.py
```

Lo script salva i report `executionStats` nella cartella `explain/`, separando i risultati prima e dopo la creazione di ogni indice.

## Statistiche del database

Dopo aver importato i dati e creato gli indici, eseguire:

```bash
python3 stats/estrai_stats.py
```

Il comando salva in `stats/stats.json` il risultato di `db.stats()` e di `stats()` per le collezioni `film`, `persone`, `finanze` e `oscar`, inclusi conteggi, dimensioni e informazioni sugli indici.

## Operazioni CRUD

### Create

```bash
python3 crud/create_oscar.py
```

Inserisce o aggiorna in modo idempotente un record Oscar con `upsert` e `$setOnInsert`.
È un record di test esplicitamente marcato (`Year: TEST`, `Category: TEST CRUD`), non un premio storico; rimuoverlo con `crud/delete_oscar.py`.

### Read

```bash
python3 crud/read_film.py
```

Cerca i migliori film di fantascienza dal 2010 ordinando per voto medio.

### Update

Aggiornamento dei dati finanziari:

```bash
python3 crud/update_finanze.py
```

Aggiornamento dell'array `film_celebri_refs`:

```bash
python3 crud/update_persone.py
```

### Delete

```bash
python3 crud/delete_oscar.py
```

Cancella un record Oscar di test tramite i suoi campi identificativi.

## Query e aggregation

Query semplici:

```bash
python3 queries/q1_catalogo.py
python3 queries/q2_persone.py
python3 queries/q3_flop.py
```

Pipeline di aggregation:

```bash
python3 queries/agg1_roi_film.py
python3 queries/agg2_persone_portafoglio.py
python3 queries/agg3_oscar_attori.py
python3 queries/agg4_oscar_registi.py
```

I parametri principali delle query, come soglie di budget, voto, ruolo e ordinamento, possono essere modificati direttamente all'inizio dei rispettivi file Python.

## Verifica rapida del database

Nella shell MongoDB verificare i nomi delle collezioni:

```javascript
use progetto_dms
show collections
```

Controllare il numero di documenti e le statistiche:

```javascript
db.film.countDocuments()
db.persone.countDocuments()
db.finanze.countDocuments()
db.oscar.countDocuments()

db.film.stats()
db.persone.stats()
db.finanze.stats()
db.oscar.stats()
```

