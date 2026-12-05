---
name: analyse-donnees
description: Charger pour nettoyer, valider ou transformer le DataFrame des Pokémon avec pandas + numpy (agent analyse, scripts/analyze.py) : schéma attendu, validation avant graphiques, éclatement des types, gestion des NaN.
---

# Analyse de données (pandas + numpy)

## Schéma attendu du DataFrame

Colonnes : `numero` (int), `nom`, `type` (ex. `"Grass/Poison"`), `generation` (int),
`taille_m` (float), `poids_kg` (float), `image` (chemin), `texte`, et après analyse
`couleurs` (liste de 1 à 3 triplets RGB).

## Fonctions de `scripts/analyze.py` à réutiliser

- `nettoyer_df(df)` : `pd.to_numeric(..., errors="coerce")`, chaînes nettoyées, `dropna` sur `numero`/`nom`, déduplication sur `numero`.
- `valider_df(df, besoin_couleurs=False)` -> `(ok, erreurs)` : **toujours appeler avant un graphique** ; vérifie colonnes, types numériques, NaN de `numero`, format des couleurs (accepte la chaîne relue d'un CSV via `ast.literal_eval`).
- `types_separes(df)` : `df.assign(type=df["type"].str.split("/")).explode("type")` — une ligne par couple (Pokémon, type) ; le total des barres dépasse donc le nombre de Pokémon.
- `ajouter_couleurs(df)` -> `(df, manquantes)` : calcule `couleurs` depuis les images.

## Règles

- Une valeur manquante reste `NaN`/`None` : **ne jamais inventer de donnée**.
- `np.nan` pour taille/poids absents ; `np.log10` uniquement sur des valeurs strictement positives.
- Un DataFrame invalide bloque les graphiques : remonter les erreurs, ne pas tracer.
