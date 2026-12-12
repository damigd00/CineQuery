# Relazione – CineQuery

**Componenti:** DANIELE MIRANDA, IE22700032 - MARCO NOVISSIMO, IE22700044

---

## Dominio e applicazione (max 150 parole)

Il progetto realizza il backend documentale di CineQuery, una piattaforma di analytics per esplorare film, cast e crew, incassi e premi. Integra cataloghi IMDb, dati economici TMDB e vincitori Oscar per supportare ricerche, filmografie e classifiche di ROI e botteghino. Si rivolge ad analisti e ricercatori; il carico è soprattutto di lettura analitica, con scritture occasionali per aggiornare crediti, bilanci e premi. Il catalogo comprende centinaia di migliaia di film e milioni di persone. Fonti e preprocessing sono documentati in una sezione finale.

---

## 1. Operazioni e workload

| ID | Operazione | Tipo (R/W) | Frequenza stimata (A/M/B) | Campi di filtro/ordinamento | Motivazione della stima (1-2 righe) |
| :--- | :--- | :---: | :---: | :--- | :--- |
| OP1 | Ricerca film nel catalogo per genere, anno e valutazione media | R | Alta (A) | `generi`, `anno`, `valutazioni.voto_medio` | È la query principale di navigazione utente nelle pagine di esplorazione del catalogo. |
| OP2 | Consultazione scheda film con cast/crew e anagrafica persone | R | Alta (A) | `persone.nome`, `cast_e_crew.id_persona`, `cast_e_crew.ruolo`, `film._id` | Ogni apertura di un titolo o profilo richiede i ruoli e i nomi degli artisti coinvolti. |
| OP3 | Classifiche economiche: incassi, ROI, film più costosi e flop ad alto budget | R | Media (M) | `finanze.imdb_id`, `finanze.budget`, `finanze.revenue`, `cast_e_crew.ruolo` | Report analitici consultati periodicamente per confrontare scala, efficienza e rischio economico. |
| OP4 | Classifiche Oscar per attori/registi e analisi economica dei film premiati | R | Bassa (B) | `oscar.FilmId`, `oscar.Category`, `finanze.revenue` | Analisi storico-economica eseguita saltuariamente per confrontare prestigio e resa al botteghino. |
| OP5 | Aggiornamento botteghino (`upsert` su `finanze`) e `film_celebri_refs` (`$push` su `persone`) | W | Media (M) | `finanze.imdb_id`, `persone._id`, `persone.film_celebri_refs` | Gli incassi in sala cambiano periodicamente e i titoli di punta di un artista possono evolversi. |
| OP6 | Inserimento e rimozione puntuale di un record Oscar (`upsert`/`deleteOne`; fixture CRUD sintetica) | W | Bassa (B) | `oscar.Year`, `oscar.Category`, `oscar.FilmId` | Serve a testare la correzione o manutenzione episodica dei riconoscimenti senza alterare i dati storici. |

---

## 2. Modellazione (max 120 parole per relazione)

### Relazione 1: `film` ↔ `persone` (partecipazione a cast e crew)
* **Cardinalità:** N:M
* **Scelta:** Ibrido: `film` incorpora `cast_e_crew` con `{id_persona, ruolo, personaggio}`; l'anagrafica resta in `persone` (referencing su `_id`) con `film_celebri_refs` (max 4 ID).
* **Alternativa scartata (eventuale):** Embedding dell'anagrafica in `film`: OP2 legge il cast, non i profili, e OP5 dovrebbe riallineare ogni copia; embedding dei film in `persone`: liste illimitate.
* **Operazioni che motivano la scelta:** OP2 (ruoli immediati), OP3 (filtro su `ruolo`), OP5 (`$push` su `film_celebri_refs`).
* **Rischio al crescere dei dati:** `cast_e_crew` cresce con le produzioni corali (campione di 1000 film: media circa 12 crediti, massimo 46), lontano dai 16 MB.

**Esempio:**

```json
// Collezione: film
{
  "_id": "tt1375666",
  "titolo": "Inception",
  "anno": 2010,
  "durata": 148,
  "generi": [
    "Adventure",
    "Sci-Fi",
    "Thriller"
  ],
  "valutazioni": {
    "voto_medio": 8.8,
    "numero_voti": 2884847
  },
  "cast_e_crew": [
    {
      "id_persona": "nm0000138",
      "ruolo": "actor",
      "personaggio": ["Cobb"]
    },
    {
      "id_persona": "nm0634240",
      "ruolo": "director",
      "personaggio": null
    }
  ]
}

// Collezione: persone
{
  "_id": "nm0000138",
  "nome": "Leonardo DiCaprio",
  "anno_nascita": 1974,
  "anno_morte": null,
  "professioni": [
    "producer",
    "actor",
    "writer"
  ],
  "film_celebri_refs": [
    "tt0407887",
    "tt0993846",
    "tt0338751",
    "tt0120338"
  ]
}
```

---

### Relazione 2: `film` ↔ `finanze` (dati economici di budget e incasso)
* **Cardinalità:** 1:1 (parziale / opzionale)
* **Scelta:** Referencing tramite collezione separata `finanze`, collegata a `film._id` mediante `imdb_id`, che ne contiene lo stesso valore.
* **Alternativa scartata:** Embedding in `film`: i dati economici esistono per 13.487 film su 754.968 e OP5 li aggiorna indipendentemente dal catalogo.
* **Operazioni che motivano la scelta:** OP3 e OP4 aggregano `film` e `finanze`; OP5 aggiorna periodicamente i bilanci.
* **Rischio al crescere dei dati:** Nessun array illimitato né documenti gonfi; l'indice su `imdb_id` rende efficienti i `$lookup`. L'unicità di `imdb_id` non è imposta.

**Esempio:**

```json
// Collezione: finanze
{
  "_id": {
    "$oid": "6af5c23e49615b7058400048"
  },
  "imdb_id": "tt1375666",
  "budget": 160000000,
  "revenue": 839030630
}
```

---

### Relazione 3: `film` ↔ `oscar` (premi vinti Academy Awards associati a un film)
* **Cardinalità:** 1:N
* **Scelta:** Referencing tramite collezione separata `oscar`, collegata a `film._id` tramite `FilmId`, con i campi `Year`, `Category`, `Name` e `Film`.
* **Alternativa scartata:** Embedding in `film`: OP4 classifica per categoria e nome su tutti i premi, e un array sparso in 754.968 film complicherebbe quei raggruppamenti.
* **Operazioni che motivano la scelta:** OP4 analizza i vincitori e li collega ai ricavi con `$lookup`.
* **Rischio al crescere dei dati:** Crescita lineare, nessun array illimitato. `Name` e `Film` duplicano nome e titolo, ma sono dati storici del premio e non vanno riallineati.

**Esempio:**

```json
// Collezione: oscar
{
  "_id": {
    "$oid": "6af5ca97f967a8c392be672f"
  },
  "Year": "1992",
  "Category": "ACTOR IN A LEADING ROLE",
  "Name": "Al Pacino",
  "Film": "Scent of a Woman",
  "FilmId": "tt0105323"
}
```

---

## 3. Validazione (max 100 parole)

[applica_validatori.py](./schema/applica_validatori.py), `validationLevel: moderate`.
- `film`: `_id` `tt…` e `titolo` obbligatori (identità); `anno`/`durata` int o null (bloccano stringhe); `voto_medio` 0–10; `cast_e_crew` con `id_persona` `nm…` e `ruolo` obbligatori, `personaggio` array.
- `persone`: `_id` `nm…` e `nome` obbligatori.
- `finanze`: `imdb_id` obbligatorio; `budget`/`revenue` ≥ 0 (niente importi negativi).
- `oscar`: `FilmId` obbligatorio (legame con `film`), altri campi stringa o null.

**Vincolo NON imposto e motivo:** unicità di `imdb_id` e integrità referenziale verso `film`: MongoDB non ha chiavi esterne; le garantiscono importatori e CRUD.

**Esempio di inserimento rifiutato:** [applica_validatori.py](./schema/applica_validatori.py) → `anno` deve essere int/long/null → MongoDB restituisce l'errore di validazione:

**Documento rifiutato (collezione `film`):**

```json
{
  "_id": "tt9999999",
  "titolo": "Test Non Valido",
  "anno": "duemilaventisei"
}
```

**Errore restituito da MongoDB:**

```text
Document failed validation, full error: {'index': 0, 'code': 121, 'errmsg': 'Document failed validation', 'errInfo': {'failingDocumentId': 'tt9999999', 'details': {'operatorName': '$jsonSchema', 'schemaRulesNotSatisfied': [{'operatorName': 'properties', 'propertiesNotSatisfied': [{'propertyName': 'anno', 'details': [{'operatorName': 'bsonType', 'specifiedAs': {'bsonType': ['int', 'long', 'null']}, 'reason': 'type did not match', 'consideredValue': 'duemilaventisei', 'consideredType': 'string'}]}]}]}}}
```

---

## 4. CRUD (max 80 parole)

| Operazione | File | OP di riferimento (sezione 1) |
| :--- | :--- | :---: |
| Create/upsert Oscar sintetico | [create_oscar.py](./crud/create_oscar.py) | OP6 |
| Read film | [read_film.py](./crud/read_film.py) | OP1 |
| Update/upsert finanze | [update_finanze.py](./crud/update_finanze.py) | OP5 |
| Update array annidato con `$push`, `$ne` e `$slice` | [update_persone.py](./crud/update_persone.py) | OP5 |
| Delete della fixture Oscar | [delete_oscar.py](./crud/delete_oscar.py) | OP6 |

**Coerenza dei dati duplicati:** importatori e upsert finanziari/Oscar verificano prima il riferimento a `film`; l'update di `film_celebri_refs` controlla il film, evita duplicati e limita l'array a quattro elementi. Gli upsert sono idempotenti in sequenza ma, senza indici `unique`, non garantiscono unicità concorrente. Il delete CRUD rimuove solo la fixture sintetica. Cancellare un film richiede pulire separatamente i riferimenti collegati e non è atomico.

---

## 5. Indici (max 100 parole per indice)

| Indice | OP servite | Stage prima → dopo | docsExamined prima → dopo | keysExamined prima → dopo | nReturned | ms prima → dopo | File explain |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :--- |
| `finanze.imdb_id` (`1`) | OP3, OP4, OP5 | `COLLSCAN` → `FETCH -> IXSCAN` | `13487` → `1` | `0` → `1` | `1` | `19` → `4` | `explain/finanze_imdb_id_prima.json`, `explain/finanze_imdb_id_dopo.json` |
| `oscar.FilmId` (`1`) | OP4 | `COLLSCAN` → `FETCH -> IXSCAN` | `1945` → `1` | `0` → `1` | `1` | `1` → `1` | `explain/oscar_filmid_prima.json`, `explain/oscar_filmid_dopo.json` |
| `film` (`generi: 1`, `valutazioni.voto_medio: -1`, `valutazioni.numero_voti: -1`, `anno: 1`) | OP1 | `SORT -> COLLSCAN` → `LIMIT -> FETCH -> IXSCAN` | `754968` → `20` | `0` → `72` | `20` | `4076` → `3` | `explain/film_op1_esr_prima.json`, `explain/film_op1_esr_dopo.json` |
| `persone.nome` (`1`) | OP2 | `COLLSCAN` → `FETCH -> IXSCAN` | `15776173` → `16` | `0` → `16` | `16` | `2583` → `1` | `explain/persone_nome_prima.json`, `explain/persone_nome_dopo.json` |
| `film` (`cast_e_crew.id_persona: 1`, `cast_e_crew.ruolo: 1`, multikey) | OP2 | `SORT -> COLLSCAN` → `SORT -> FETCH -> IXSCAN` | `754968` → `14` | `0` → `14` | `14` | `534` → `0` | `explain/film_cast_persona_prima.json`, `explain/film_cast_persona_dopo.json` |

*(Nota: i valori `0 ms` indicano tempi sub-millisecondo arrotondati da MongoDB, non un'esecuzione a tempo zero.)*

**Indici composti – ordine dei campi (se ESR):**
- `film` (OP1): **E** `generi` filtra il genere; **S** `valutazioni.voto_medio`, `valutazioni.numero_voti` coprono l'ordinamento; **R** `anno` è in coda per il filtro temporale. Le soglie su voto e numero di voti compaiono negli `indexBounds`. L'`explain` usa gli stessi filtri, ordinamento e limite di Q1.
- `film` multikey (OP2): `id_persona` e `ruolo` sono entrambi in Equality (`$elemMatch`). `id_persona` precede `ruolo` perché è più selettivo e l'indice serve anche quando `ruolo` è omesso (Q2 con `RUOLO = None`). L'ordinamento per `anno` resta uno stage `SORT` su 14 documenti: un terzo campo non servirebbe.

**Indice su `persone.nome` (OP2):** Q2 usa una ricerca per prefisso con intervallo `$gte`/`$lt`, case-sensitive, quindi gli `indexBounds` si restringono a 16 chiavi esaminate per 16 risultati. Le regex possono funzionare con l'indice quando il prefisso è leggibile, ma una regex non ancorata, case-insensitive o con caratteri escapati in modo improprio può scansionare l'intero indice.

**Indice scartato (e perché):**
Scartato l'indice multikey su `cast_e_crew.personaggio`: nessuna operazione del workload (`OP1–OP6`) filtra per personaggio; l'indice aggiungerebbe spazio e costi di manutenzione senza beneficio per le letture previste.

---

## 6. Query e aggregation

Il codice completo è negli script collegati; qui sono riepilogati i comportamenti e, per ogni pipeline, il ruolo degli stage.

### A. Query (`find`)

#### Q1 ([q1_catalogo.py](./queries/q1_catalogo.py) — OP1): Ricerca catalogo per genere, anno minimo, voto minimo e soglia di voti
Filtra i film del genere `"Sci-Fi"` a partire dal `2010` con valutazione media `>= 7.5` e soglia minima di voti (`valutazioni.numero_voti >= 10000`), proiettando i campi essenziali, ordinando per voto medio e numero di voti decrescenti e limitando a `20` risultati.

#### Q2 ([q2_persone.py](./queries/q2_persone.py) — OP2): Filmografia filtrata per nome persona tramite `$in`, `$elemMatch` e proiezione posizionale
A partire dall'inizio del nome ricercato (ricerca per prefisso tramite intervallo `$gte`/`$lt`, per usare l'indice su `persone.nome`), lo script risolve prima gli identificativi corrispondenti sulla collezione `persone` e poi esegue una `find` su `film` con `$elemMatch` e `$in` sull'array `cast_e_crew` (con filtro opzionale su `ruolo`), restituendo titolo, anno, voto medio e solo il credito corrispondente tramite la proiezione posizionale `"cast_e_crew.$"`, ordinati per anno decrescente (`limit(20)`).  
#### Q3 ([q3_flop.py](./queries/q3_flop.py) — OP3): Film con ricavi inferiori al budget su soglia minima di spesa (`$expr` e `$in`) 
Individua su `finanze` i bilanci con budget almeno pari alla soglia minima (`$gte: 100000000`) e `revenue >= 0` in cui `revenue` è minore di `budget` confrontando due campi dello stesso documento tramite `$expr`, ordinati per ricavi crescenti (`limit(30)`), risolvendo poi `titolo` e `anno` dalla collezione `film` tramite `$in` e calcolando in applicazione la `perdita_lorda` (`budget - revenue`).

---

### B. Pipeline di aggregation

#### AG1 ([agg1_roi_film.py](./queries/agg1_roi_film.py) — OP3): Classifica dei film per incasso totale (`revenue`) o ROI percentuale
Partendo da `finanze`, filtra i bilanci con budget di almeno `10.000.000` e ricavo non negativo, collega i film tramite `imdb_id`, calcola il ROI e restituisce i primi `20` risultati:

| Stage | Ruolo (1 riga) |
| :--- | :--- |
| `$match` | Filtra in `finanze` i bilanci con budget almeno pari alla soglia minima e ricavo non negativo. |
| `$lookup` | Collega ogni bilancio al film tramite `imdb_id` e `film._id`. |
| `$unwind` | Appiattisce l'array `film` associato al bilancio. |
| `$project` | Espone i dati del film, budget e ricavi e calcola `roi_percentuale`. |
| `$sort` | Ordina per `roi_percentuale` o `revenue` decrescente. |
| `$limit` | Trattiene i primi 20 risultati. |

**L'ordine degli stage influisce sulle prestazioni?**
Sì: filtrare presto i documenti non validi o sotto soglia riduce i calcoli successivi, mentre mettere `$sort` prima di `$limit` garantisce il taglio dopo l'ordinamento.

---

#### AG2 ([agg2_persone_portafoglio.py](./queries/agg2_persone_portafoglio.py) — OP3): Registi o attori per ricavi complessivi e ROI di portafoglio
Lo script parte da `finanze`, filtra bilanci con budget di almeno `100.000.000` e ricavi non negativi, collega i film e espande `cast_e_crew`. Seleziona i ruoli `actor` e `actress` (il ruolo copre quindi entrambi), deduplica la coppia persona-film ed evita doppi conteggi, quindi aggrega per persona e restituisce i primi `20` risultati:

| Stage | Ruolo (1 riga) |
| :--- | :--- |
| `$match` (bilanci) | Filtra in `finanze` budget minimo e ricavi non negativi. |
| `$lookup` (`film`) | Collega i bilanci ai film tramite `imdb_id` e `_id`. |
| `$unwind` (`film`) | Appiattisce l'array `film` associato al bilancio. |
| `$unwind` (`cast_e_crew`) | Espande i singoli membri di cast e crew di ogni film. |
| `$match` (`ruolo`) | Seleziona `actor` e `actress`, oppure `director` impostando `RUOLI`. |
| `$group` (dedup) | Raggruppa per `(persona, film)` evitando doppi conteggi anche con `imdb_id` ripetuti. |
| `$group` (persona) | Conta i film e somma budget e ricavi per persona, raccogliendo i titoli. |
| `$project` (ROI) | Calcola `roi_portafoglio_percentuale` sul totale aggregato. |
| `$lookup` / `$unwind` (`persone`) | Collega l'anagrafica conservando i record senza corrispondenza. |
| `$project` (output) | Espone nome, ruolo, titoli considerati e metriche di portafoglio. |
| `$sort` / `$limit` | Ordina il portafoglio e limita a 20 risultati. |

**L'ordine degli stage influisce sulle prestazioni?**
Sì: partire da `finanze` limita subito i bilanci rilevanti; il `$match` sul ruolo segue il join con `film` perché il credito è incorporato nel documento film. Il primo `$group` riduce i duplicati persona-film prima delle aggregazioni per persona e del join finale con `persone`.

---

#### AG3 ([agg3_oscar_attori.py](./queries/agg3_oscar_attori.py) — OP4): Attori/attrici con più riconoscimenti Oscar
Filtra le categorie attoriali in `oscar`, esclude valori vuoti o non testuali su `Name`, raggruppa per nominativo conteggiando i record e raccogliendo film, categorie e anni (`limit(20)`):

| Stage | Ruolo (1 riga) |
| :--- | :--- |
| `$match` | Filtra le categorie di recitazione e scarta nominativi vuoti o non validi. |
| `$group` | Raggruppa per `Name` contando i record e raccogliendo insiemi distinti di film, categorie e anni. |
| `$sort` | Ordina per `numero_riconoscimenti` decrescente e per nome crescente a parità. |
| `$limit` | Limita la classifica ai primi 20 risultati. |
| `$project` | Formatta i campi finali omettendo `_id`. |

**L'ordine degli stage influisce sulle prestazioni?**
Sì: eseguire `$match` all'inizio riduce subito il numero di documenti passati a `$group`, dove si costruiscono gli insiemi `$addToSet`.

---

#### AG4 ([agg4_oscar_registi.py](./queries/agg4_oscar_registi.py) — OP4): Registi con più riconoscimenti Oscar
Applica la stessa logica di aggregazione su `oscar` filtrando le categorie di regia (`DIRECTING` e varianti storiche) per classificare i registi con più record Oscar (`limit(20)`):

| Stage | Ruolo (1 riga) |
| :--- | :--- |
| `$match` | Seleziona le categorie di regia escludendo valori non testuali o mancanti su `Name`. |
| `$group` | Aggrega per regista conteggiando i record e raccogliendo film, categorie e anni distinti. |
| `$sort` | Ordina per numero di riconoscimenti decrescente e per nome crescente a parità. |
| `$limit` | Restringe l'output ai primi 20 registi. |
| `$project` | Formatta i campi in uscita omettendo `_id`. |

**L'ordine degli stage influisce sulle prestazioni?**
Sì: filtrare con `$match` prima di `$group` evita di raggruppare categorie non richieste e riduce la memoria usata da `$addToSet`.

---

## 7. Riflessione critica e uso dell'AI (max 250 parole)

**Parti in cui è stata usata l'AI:** scrittura e revisione degli script, confronto tra modelli di dati e individuazione di criticità.

**Un suggerimento rifiutato e perché:** incorporare in ogni documento `film` l'intera anagrafica delle persone. L'abbiamo valutato rispetto a OP2 (consultazione del cast) e OP5 (aggiornamento dei dati): abbiamo mantenuto incorporati solo `id_persona`, ruolo e personaggio, lasciando i profili in `persone` per evitare duplicazioni e aggiornamenti a ventaglio.

**Un caso in cui lo strumento ha sbagliato:** nello script che classifica gli attori per incassi (`agg2`), il codice cercava solo il ruolo `actor`. In IMDb però le attrici hanno un ruolo a parte, `actress`, quindi venivano escluse dalla classifica senza nessun errore. Ce ne siamo accorti guardando i ruoli presenti nei dati di esempio, dove le `actress` erano circa 2.000 contro circa 3.500 `actor`. Abbiamo corretto cercando entrambi i ruoli.

**La decisione di cui siamo meno convinti:** mantenere `finanze` separata. Evita di appesantire ogni film con dati spesso assenti, ma richiede `$lookup`; partire da `finanze` nelle pipeline ne contiene il costo. Incorporare i bilanci semplificherebbe alcune letture, a costo di duplicare dati opzionali.

---

## Appendice – Fonti e preprocessing

**Fonti** (snapshot locali: IMDb 30/10/2026, TMDB 12/11/2026; comandi di download e licenze in `README.md` e `dataset/README.md`):

| File | Fonte | Uso |
| :--- | :--- | :--- |
| `title.basics.tsv`, `title.ratings.tsv`, `name.basics.tsv`, `title.principals.tsv` | IMDb Non-Commercial Datasets | `film`, `persone`, `cast_e_crew` |
| `TMDB_all_movies.csv` | Kaggle, TMDB + IMDb (A. Vourc'h) | `finanze` (`imdb_id`, `budget`, `revenue`) |
| `full_data.csv` | Kaggle, The Oscar Award 1927–2026 (v13) | `oscar` |

**Preprocessing:**
- `film`: solo `titleType = movie`; `valutazioni` è omesso se mancano i voti.
- `cast_e_crew`: `personaggio` convertito da stringa JSON ad array; l'import azzera il cast esistente, quindi si può rilanciare.
- Duplicati: per gruppi con stesso titolo e anno si tiene il record referenziato, poi quello con più voti e cast più completo; i riferimenti pendenti in `film_celebri_refs` vengono rimossi.
- `finanze`: solo budget e ricavi positivi con `imdb_id` presente in `film`; 1.294 orfani esclusi, restano 13.487 record su 14.781.
- `oscar`: solo vincitori con un singolo `FilmId` valido presente in `film`; restano 1.945 record.
