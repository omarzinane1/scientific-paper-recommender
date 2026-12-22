# Module de recherche

Python 3.11, uv et lockfile. Les notebooks 00–22 couvrent le pipeline complet. Le moteur accepte TF-IDF CSR et MiniLM dense. Voir [reproductibilité](../docs/REPRODUCIBILITY.md) et [résultats](../docs/EXPERIMENTS.md).

```powershell
uv sync --locked --group dev --group nlp --extra tracking
uv lock --check
uv pip check
uv run --locked --no-sync pytest -c tests/pytest.ini tests
uv run --locked --no-sync ruff check --config configs/ruff.toml src tests scripts
uv run --locked --no-sync ruff format --check --config configs/ruff.toml src tests scripts
docker compose build model-cpu
docker compose run --rm model-cpu pytest -c tests/pytest.ini tests --run-docker
```

Les données brutes sont montées en lecture seule dans Docker ; les sorties restent locales. Les tests synthétiques ne nécessitent pas les données réelles. Le workflow model-ci.yml contrôle qualité et tests CPU. Le dernier rebuild local a échoué à l’export de snapshot ; ne pas confondre tests sur image disponible et validation d’une nouvelle image.
