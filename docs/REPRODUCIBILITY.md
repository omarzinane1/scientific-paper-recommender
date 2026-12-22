# Reproductibilité

Sources : [Scholar Inbox](https://github.com/avg-dev/scholar_inbox_datasets), [arXiv metadata](https://www.kaggle.com/datasets/Cornell-University/arxiv). Respecter les licences ; conserver interactions et identifiants utilisateur localement. Ne pas redistribuer les données ou artefacts sans vérification des droits.

## Exécution

Depuis model/ : `uv sync --locked --group dev --group nlp --extra tracking`, puis `uv run --locked --no-sync jupyter lab`. Les notebooks 00–22 documentent la chaîne EDA, validation, nettoyage, métadonnées, pilotes, entraînement, évaluation et export. Les notebooks Kaggle nécessitent leur environnement propre. Les notebooks nettoyés ne contiennent pas nécessairement leurs sorties historiques.

| Étape | Run historique |
|---|---|
| Prétraitement | 20261212T012208886194Z_4f992b16de |
| Jointure catalogue | 20261218T103814484304Z_8240a9b4d97a |
| TF-IDF complet | 20261219T004533569874Z_8cdf9f34013e |
| MiniLM aligné | 20261222T094455666361Z_a451f2a1b434 |
| Comparaison | 20261222T105726499220Z_111855cdd865 |
| Export TF-IDF | 20261219T012507659465Z_8c438a34bcb1 |
| Export MiniLM | 20261222T183500519901Z_90db4dc76cc2 |

Les embeddings sont dans data/embeddings/full/<run_id>. Les exports sont dans model/artifacts/models/production/<run_id>. Le bundle MiniLM contient manifest.json, matrix.npy, index.parquet, catalog.parquet, global_theta.npy et popularity.npy. Le chargeur vérifie les empreintes, tailles, dimensions, alignement et valeurs numériques. Les identifiants de runs sont historiques : une nouvelle exécution peut produire de nouveaux chemins ; adapter les overlays et vérifier les manifestes.

MiniLM : all-MiniLM-L6-v2, révision 1110a243fdf4706b3f48f1d95db1a4f5529b4d41, 384 dimensions, 256 tokens, moyenne masquée et normalisation L2. TF-IDF : 30 000 features, unigrammes/bigrammes, min_df=2, sublinear_tf, L2, float32. Les deux snapshots arXiv diffèrent ; l’égalité exacte des textes n’est pas établie.
