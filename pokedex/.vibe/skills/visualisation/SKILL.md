---
name: visualisation
description: Charger pour produire des graphiques du Pokédex avec matplotlib + seaborn (scripts/visualize.py) : fonctions qui renvoient une Figure, titres en français, validation du DataFrame avant tracé, backend Agg pour les scripts.
---

# Visualisation (matplotlib + seaborn)

## Contrat des fonctions de `scripts/visualize.py`

- Chaque fonction **renvoie la figure** (`fig, ax = plt.subplots(...)` puis `return fig`), ne l'affiche pas : `app.py` fait `st.pyplot(fig)`, le CLI fait `fig.savefig(...)`.
- Titres et libellés d'axes **en français**.
- Backend `matplotlib.use("Agg")` en tête de module : rendu sans écran (tests, serveur).
- Registre `GRAPHES` : nom lisible -> fonction, utilisé par l'interface Streamlit.

## Fonctions disponibles

- `fig_types(df)` : `sns.barplot` horizontal des types (via `analyze.types_separes`), du plus courant au moins courant.
- `fig_generations(df)` : nombre de Pokémon par génération.
- `fig_regression(df)` : `sns.regplot` poids ~ taille, en linéaire et en `log10`, côte à côte (`plt.subplots(1, 2)`).
- `fig_taille_generation(df)` : `sns.boxplot` de la taille par génération.
- `fig_palette_type(df, type_choisi, n)` : planche 2 x n (illustration + `imshow` des couleurs) pour un type.

## Règles

- **Valider avant de tracer** : chaque fonction appelle `analyze.valider_df` (ValueError si invalide) — aucun graphique sur des données non vérifiées.
- La colonne `couleurs` peut arriver du CSV sous forme de chaîne : utiliser le helper `_couleurs_depuis_cellule`.
- `plt.close(fig)` côté appelant si la figure n'est pas affichée (évite les fuites mémoire).
