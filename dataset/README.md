# Preparazione dei dataset

I file sorgente non sono inclusi nel repository: occupano diversi GB e sono soggetti alle condizioni delle rispettive fonti. Scaricarli e collocarli qui, mantenendo esattamente i nomi indicati.

## IMDb

I quattro file TSV ufficiali sono aggiornati quotidianamente. Dalla root del progetto, scaricarli e decomprimerli con:

```bash
mkdir -p dataset
for f in title.basics.tsv title.ratings.tsv name.basics.tsv title.principals.tsv; do
  curl -fL "https://datasets.imdbws.com/${f}.gz" | gzip -dc > "dataset/${f}"
done
```

L'uso dei dati IMDb è soggetto ai [termini IMDb per i dataset non commerciali](https://developer.imdb.com/non-commercial-datasets/).

## Kaggle

Installare e configurare la [Kaggle API](https://www.kaggle.com/docs/api) con il proprio account, poi eseguire dalla root del progetto:

```bash
kaggle datasets download -d alanvourch/tmdb-movies-daily-updates -f TMDB_all_movies.csv -p dataset --unzip
kaggle datasets download -d unanimad/the-oscar-award -f full_data.csv -p dataset --unzip
```

In alternativa, scaricare i due file dalle pagine [TMDB](https://www.kaggle.com/datasets/alanvourch/tmdb-movies-daily-updates) e [Oscar](https://www.kaggle.com/datasets/unanimad/the-oscar-award), estrarli se necessario e copiarli in questa cartella.

## Controllo

Prima di importare, verificare che esistano:

```text
dataset/title.basics.tsv
dataset/title.ratings.tsv
dataset/name.basics.tsv
dataset/title.principals.tsv
dataset/TMDB_all_movies.csv
dataset/full_data.csv
```

I programmi di importazione controllano questi percorsi prima di cancellare o modificare le collezioni MongoDB.
