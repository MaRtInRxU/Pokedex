---
name: scraping-web
description: Charger pour toute tâche de scraping de pokemondb.net avec requests + BeautifulSoup (agent collecte, scripts/collect.py) : délai de 2 s entre requêtes, User-Agent, cache disque, gestion d'erreurs, sélecteurs HTML connus.
---

# Scraping web (requests + BeautifulSoup)

## Règles du site pokemondb.net

- `robots.txt` impose `Crawl-delay: 2` : attendre **2 secondes avant chaque requête HTTP** (`time.sleep` dans `demander()`, constante `DELAI_ENTRE_REQUETES` dans `scripts/common.py`).
- Toujours envoyer un en-tête `User-Agent` identifiable, un `timeout`, et `stream=True` pour les images.
- Code de statut != 200 : afficher le code et l'URL, renvoyer `None`. Une erreur réseau renvoie aussi `None`.
- **Cache disque obligatoire** : une page ou une image déjà téléchargée est relue localement et n'est jamais re-téléchargée (`recuperer_page()`, `telecharger_image()`).

## Réutiliser les scripts existants (ne pas réécrire)

- `scripts/common.py` : `demander(url, stream, delai)`, `recuperer_page(url, chemin)`, constantes (`BASE_URL`, `PAGE_LISTE`, `USER_AGENT`, `TIMEOUT`).
- `scripts/collect.py` : `liste_pokemon()`, `choisir(adresses, n)`, `page(url)`, `telecharger_image(soup, chemin)`, `extraire_texte(soup)`, `extraire_generation(texte)`, `extraire_fiche(url)`, `construire_df(adresses)`.

## Sélecteurs connus (vérifiés sur les pages en cache de `../data/`)

- Page liste `/pokedex/all` : `table#pokedex`, liens `href="/pokedex/<nom>"` (dédupliquer : un Pokémon a plusieurs formes).
- Fiche : première `<img>` de `<main>` (artwork) ; texte principal = `<p>` **directs** de `<main>` (`recursive=False`) ; données chiffrées = `table.vitals-table`, lignes `<th>`/`<td>` (`National №`, `Type`, `Height`, `Weight`).
- `Height`/`Weight` : extraire le nombre avant `m`/`kg` par regex (`r"([\d.]+)\s*m"`), le reste est en unités impériales.

## Pièges

- `Image.open(r.raw)` exige `stream=True` dans la requête.
- Champ absent -> `None`/`np.nan` : **ne jamais inventer de valeur**.
- Les tests ne touchent jamais au réseau : fixtures locales + `requests.get` simulé (`tests/conftest.py`).
