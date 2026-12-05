# Pokédex agentique

Application **Streamlit** qui scrape [pokemondb.net/pokedex](https://pokemondb.net/pokedex/all),
télécharge les images, nettoie les données, calcule les couleurs dominantes, produit des
graphiques interactifs et exporte le tout en CSV — le tout organisé en **architecture agentique** :
un coordinateur orchestre quatre agents, chacun appuyé par un **script Python intermédiaire**
dans `scripts/` et des **skills** documentés dans `.vibe/skills/`.

> Les tâches concrètes (requêtes HTTP, parsing, calculs, écritures de fichiers) sont exécutées
> **uniquement par les scripts** — jamais directement par le LLM, qui se contente d'orchestrer.

## Architecture

```
pokedex/
├── app.py                     # interface Streamlit (orchestration visuelle uniquement)
├── requirements.txt
├── pytest.ini  conftest.py    # configuration des tests
├── scripts/                   # scripts intermédiaires, chacun exécutable en CLI
│   ├── common.py              #   constantes + demander() [2 s entre requêtes] + cache disque
│   ├── collect.py             #   agent collecte : scraping pages + images -> DataFrame brut
│   ├── analyze.py             #   agent analyse : nettoyage, validation, couleurs (Pillow/NumPy)
│   ├── visualize.py           #   graphiques matplotlib/seaborn (fonctions -> Figure)
│   └── export.py              #   agent export : CSV sans écrasement non confirmé
├── .vibe/
│   ├── agents/                # définitions des 4 agents (subagents Vibe, TOML)
│   │   ├── coordinateur.toml
│   │   ├── collecte.toml
│   │   ├── analyse.toml
│   │   └── export.toml
│   └── skills/                # les 5 skills documentés (SKILL.md)
│       ├── scraping-web/
│       ├── analyse-donnees/
│       ├── traitement-images/
│       ├── visualisation/
│       └── export-csv/
├── data/                      # cache disque : html/ (pages) et images/ (PNG)
├── exports/                   # CSV et figures produits
└── tests/                     # tests pytest (fixtures locales, réseau bloqué)
```

## Flux du pipeline

```
coordinateur ──► collecte (scripts/collect.py)  : liste -> choix espacé -> pages/images en cache -> df brut
             ──► analyse  (scripts/analyze.py)  : nettoyer_df -> valider_df -> couleurs -> df validé
             ──► visualisation (scripts/visualize.py) : valider_df puis figure (jamais l'inverse)
             ──► export   (scripts/export.py)   : CSV dans exports/, écrasement refusé sans confirmation
```

`app.py` enchaîne ces étapes via des boutons et affiche les résultats ; chaque script reste
indépendamment exécutable en ligne de commande (voir ci-dessous).

## Les agents

| Agent | Rôle | Pourquoi il existe | Entrée -> Sortie | Script |
|---|---|---|---|---|
| `coordinateur` | Orchestre le pipeline et agrège les erreurs | Un point unique décide de l'ordre des étapes et évite que les agents ne se contredisent | paramètres utilisateur -> rapport d'exécution | `app.py` + orchestration |
| `collecte` | Scrape le site avec cache et délai | Le réseau est lent et limité (Crawl-delay 2) : seul cet agent touche à HTTP | URL + n -> `data/html/`, `data/images/`, DataFrame brut | `scripts/collect.py` |
| `analyse` | Nettoie, valide, calcule les couleurs | Sépare la qualité des données de leur collecte ; bloque les graphiques si invalide | DataFrame brut -> DataFrame validé + `couleurs` | `scripts/analyze.py` |
| `export` | Sauvegarde en CSV de façon contrôlée | Garantit qu'on n'écrase jamais un résultat sans confirmation | DataFrame -> `exports/*.csv` | `scripts/export.py` |

Les définitions complètes (instructions de chaque agent) sont dans `.vibe/agents/*.toml` :
ce sont des subagents Vibe (`agent_type = "subagent"`) chargeables dans une session Vibe.

## Les skills

| Skill | Contenu | Utilisé par |
|---|---|---|
| `scraping-web` | requests + BeautifulSoup : délai 2 s, User-Agent, `stream=True`, cache disque, sélecteurs connus de pokemondb.net | collecte |
| `analyse-donnees` | pandas/numpy : schéma attendu, `valider_df`, `nettoyer_df`, `types_separes`, NaN jamais inventés | analyse, visualisation |
| `traitement-images` | Pillow : téléchargement streamé, sauvegarde PNG, `couleurs_principales` expliquée ligne par ligne | collecte, analyse |
| `visualisation` | matplotlib/seaborn : fonctions -> `Figure`, titres en français, backend Agg, validation avant tracé | visualisation |
| `export-csv` | export UTF-8 sans index, `FileExistsError` sans confirmation, nom horodaté alternatif | export |

## Contraintes respectées

- **2 s entre deux requêtes** : `time.sleep(DELAI_ENTRE_REQUETES)` (2.0) avant chaque requête HTTP
  dans `demander()` (`scripts/common.py`), conformément au `Crawl-delay: 2` du robots.txt.
- **Cache disque** : `data/html/<nom>.html` et `data/images/<nom>.png` ; s'ils existent, aucune
  requête n'est faite. Le cache existant du DM (`../data`) est réutilisable en lecture seule
  (case à cocher dans la barre latérale, ou `--html-dir ../data --images-dir ../data/images`).
- **Validation avant graphiques** : `analyze.valider_df()` (schéma, types numériques, NaN,
  format des couleurs) est appelée par chaque fonction de `visualize.py` ; un DataFrame invalide
  lève `ValueError`, aucun graphique n'est tracé.
- **Pas de données inventées** : champ ou image manquant -> `None`/`NaN` ; les fiches en échec
  sont sautées et comptées.
- **Pas d'écrasement sans confirmation** : `export.exporter_csv()` lève `FileExistsError`
  si la cible existe (CLI : `--force` ; Streamlit : case à cocher), et propose un nom horodaté.
- **Gestion des erreurs** : code HTTP != 200 ou exception réseau -> message + `None` ;
  `try/except` autour des traitements ; les avertissements sont affichés dans l'interface.

> Note réseau : pokemondb.net peut répondre **403** à `python-requests` depuis certains
> réseaux (protection bot de Cloudflare, indépendante du code). C'est précisément pour cela
> que le cache disque est obligatoire : avec les pages déjà téléchargées, tout fonctionne hors ligne.

## Installation et lancement

```bash
# depuis la racine du DM (dm_pokemon/), environnement uv existant :
uv pip install -r pokedex/requirements.txt     # ajoute streamlit et pytest (rien n'est supprimé)

# lancer l'interface :
cd pokedex && streamlit run app.py

# ou utiliser les scripts un par un (CLI) :
python -m scripts.collect --n 60 --html-dir ../data --images-dir ../data/images --csv exports/pokedex-brut.csv
python -m scripts.analyze --input exports/pokedex-brut.csv --output exports/pokedex.csv
python -m scripts.visualize --input exports/pokedex.csv --fig types --out exports/figs/types.png
python -m scripts.visualize --input exports/pokedex.csv --fig palette --type Fire --n 6 --out exports/figs/palette.png
python -m scripts.export --input exports/pokedex.csv --output exports/copie.csv   # refuse si existe, sauf --force

# tests (aucun appel réseau : fixtures locales + requests.get bloqué) :
cd pokedex && python -m pytest -q
```

## Tests

37 tests dans `tests/` : cache sans requête, gestion des erreurs HTTP (404, exception réseau),
parsing des fixtures HTML, extraction de fiche, couleurs sur images générées, validation du
schéma (y compris `couleurs` relu d'un CSV en chaîne), nettoyage, export avec/sans confirmation
d'écrasement, et production des figures (bloquées sur DataFrame invalide).

## Hors périmètre

Les travaux existants du DM à la racine (`dm_python_s1.ipynb`, `pokemon.csv`, `data/`, `src/`,
`pyproject.toml`) ne sont **ni modifiés ni supprimés** : le projet agentique vit entièrement
 dans ce dossier `pokedex/`.
