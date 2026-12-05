---
name: traitement-images
description: Charger pour télécharger, mettre en cache ou analyser des images de Pokémon avec Pillow (agents collecte et analyse) : lecture depuis un stream requests, sauvegarde PNG, calcul des couleurs dominantes avec quantize/getcolors et numpy.
---

# Traitement d'images (Pillow)

## Téléchargement avec cache

- `scripts/collect.py::telecharger_image(soup, chemin)` : première `<img>` de `<main>`, `stream=True` **obligatoire** pour `Image.open(r.raw)`, sauvegarde en PNG via `im.convert("RGB").save(chemin, format="PNG")`. Si `chemin` existe déjà : aucun téléchargement, le chemin est renvoyé tel quel.

## Couleurs dominantes : `scripts/analyze.py::couleurs_principales(chemin, k=3, n=32, ecart=60, fond=240)`

- `im.thumbnail((100, 100))` : miniature (ne dépasse pas 100x100), calcul plus rapide.
- `im.quantize(colors=n).convert("RGB").getcolors()` : réduit à `n` couleurs puis renvoie `(nombre_pixels, couleur)` ; `convert("RGB")` est nécessaire après `quantize` (sinon l'image est en mode palette).
- `comptes.sort(reverse=True)` : tri par nombre de pixels décroissant (la couleur dominante en premier).
- `c.min() > fond` : saute les couleurs très claires (fond blanc ~255).
- `all(np.linalg.norm(c - g) > ecart for g in couleurs)` : la candidate doit être à distance euclidienne > `ecart` de **chaque** couleur déjà retenue — d'où parfois moins de 3 couleurs renvoyées.
- Résultat : liste de listes RGB, ex. `[[143, 207, 179], [66, 111, 91], [97, 160, 115]]`.

## Règles

- Image absente ou illisible -> `None` pour `couleurs`, jamais de couleur inventée.
- Côté visualisation : `np.array([couleurs], dtype=np.uint8)` est une image de 1x3 pixels affichable avec `ax.imshow`.
