---
name: export-csv
description: Charger pour exporter les résultats du Pokédex en CSV (agent export, scripts/export.py) : écriture UTF-8 sans index, protection contre l'écrasement non confirmé, nom horodaté alternatif, bouton de téléchargement Streamlit.
---

# Export CSV contrôlé

## Fonction de `scripts/export.py`

- `exporter_csv(df, chemin, force=False)` : écrit `df.to_csv(chemin, index=False, encoding="utf-8")` et renvoie le chemin. **Si le fichier existe et `force=False`, lève `FileExistsError`** : aucun écrasement sans confirmation explicite.
- `proposer_alternatif(chemin)` : nom horodaté `out-YYYYMMDD-HHMMSS.csv` proposé quand la cible existe.

## Usages

- CLI : `python -m scripts.export --input ... --output ... [--force]` (`--force` = confirmation d'écrasement).
- Streamlit (`app.py`) : case à cocher « Je confirme l'écrasement » passée à `force=` ; sur `FileExistsError`, afficher un avertissement + le nom alternatif proposé, plus un `st.download_button` après succès.

## Règles

- Toujours `encoding="utf-8"`, `index=False` : le CSV ne contient que les données, jamais d'index pandas.
- Ne jamais modifier le contenu du DataFrame à l'export : ce qui est exporté est exactement ce qui a été collecté/analysé.
