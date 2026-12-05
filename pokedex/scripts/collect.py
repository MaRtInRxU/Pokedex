"""Agent collecte : scraping de pokemondb.net avec cache disque et délai de 2 s.

Pipeline : liste des fiches -> choix espacé -> pages (cache HTML) -> images
(cache PNG) -> extraction des champs -> DataFrame brut.

Usage CLI : python -m scripts.collect --n 60 [--data-dir data] [--csv exports/pokedex-brut.csv]
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path
from urllib.parse import urljoin

import numpy as np
import pandas as pd
from bs4 import BeautifulSoup
from PIL import Image

try:
    from . import common
except ImportError:  # exécution directe : python scripts/collect.py
    import common


def liste_pokemon(html_dir=common.HTML_DIR, delai=common.DELAI_ENTRE_REQUETES):
    """Adresses complètes et uniques des fiches depuis /pokedex/all (avec cache)."""
    html = common.recuperer_page(common.PAGE_LISTE, Path(html_dir) / "all.html", delai=delai)
    if html is None:
        return []
    soup = BeautifulSoup(html, "html.parser")
    table = soup.find("table", id="pokedex")
    if table is None:
        print("Table #pokedex introuvable dans la page /pokedex/all")
        return []
    adresses = []
    for a in table.find_all("a", href=True):
        href = a["href"]
        if href.startswith("/pokedex/"):
            adresses.append(urljoin(common.BASE_URL, href))
    # Un même Pokémon apparaît sur plusieurs lignes (formes alternatives) : on déduplique.
    return list(dict.fromkeys(adresses))


def choisir(adresses, n):
    """`n` adresses régulièrement espacées, pour couvrir toutes les générations."""
    if n <= 0 or not adresses:
        return []
    positions = np.linspace(0, len(adresses) - 1, n).round().astype(int)
    choix, vus = [], set()
    for p in positions:
        url = adresses[int(p)]
        if url not in vus:
            vus.add(url)
            choix.append(url)
    return choix


def page(url, html_dir=common.HTML_DIR, delai=common.DELAI_ENTRE_REQUETES):
    """Fiche `url` sous forme de soupe BeautifulSoup (cache : `<nom>.html`), ou None."""
    nom = common.nom_depuis_url(url)
    html = common.recuperer_page(url, Path(html_dir) / f"{nom}.html", delai=delai)
    if html is None:
        return None
    return BeautifulSoup(html, "html.parser")


def telecharger_image(soup, chemin, delai=common.DELAI_ENTRE_REQUETES):
    """Enregistre la première image de <main> dans `chemin` (.png).

    Si le fichier existe déjà, rien n'est téléchargé. Renvoie le chemin
    (str) ou None en cas d'échec. `stream=True` est indispensable pour
    lire l'image directement depuis la réponse.
    """
    chemin = Path(chemin)
    if chemin.suffix.lower() != ".png":
        chemin = chemin.with_suffix(".png")
    if chemin.exists():
        return str(chemin)
    main = soup.find("main")
    img = main.find("img") if main is not None else None
    if img is None or not img.get("src"):
        print("Pas d'image principale dans <main>")
        return None
    src = urljoin(common.BASE_URL, img["src"])
    r = common.demander(src, stream=True, delai=delai)
    if r is None:
        return None
    try:
        im = Image.open(r.raw)
        im.load()
    except Exception as e:
        print(f"Image illisible ({src}) : {e}")
        return None
    common.assurer_dossier(chemin.parent)
    im.convert("RGB").save(chemin, format="PNG")
    return str(chemin)


def extraire_texte(soup):
    """Texte principal de la fiche : les <p> placés directement sous <main>."""
    main = soup.find("main")
    if main is None:
        return ""
    return " ".join(p.get_text(" ", strip=True) for p in main.find_all("p", recursive=False))


def extraire_generation(texte):
    """Numéro de génération lu dans « ... introduced in Generation N. » (int), ou None."""
    m = re.search(r"Generation (\d+)", texte)
    return int(m.group(1)) if m else None


def _vitals(soup):
    """Dictionnaire {th: td} du premier tableau `vitals-table` de la fiche."""
    table = soup.find("table", class_="vitals-table")
    if table is None:
        return {}
    vitals = {}
    for th in table.find_all("th"):
        td = th.find_next_sibling("td")
        if td is not None:
            vitals[th.get_text(strip=True)] = td
    return vitals


def extraire_fiche(url, html_dir=common.HTML_DIR, images_dir=common.IMAGES_DIR, delai=common.DELAI_ENTRE_REQUETES):
    """Renvoie un dictionnaire (numero, nom, type, generation, taille_m, poids_kg,
    image, texte) pour une fiche, ou None si la page n'a pas pu être récupérée.

    Champ absent -> None (jamais de valeur inventée).
    """
    soup = page(url, html_dir=html_dir, delai=delai)
    if soup is None:
        return None
    nom_url = common.nom_depuis_url(url)
    image = telecharger_image(soup, Path(images_dir) / f"{nom_url}.png", delai=delai)
    texte = extraire_texte(soup)
    vitals = _vitals(soup)

    main = soup.find("main")
    h1 = main.find("h1") if main is not None else None
    nom = h1.get_text(strip=True) if h1 is not None else nom_url.capitalize()

    numero = None
    for cle, td in vitals.items():
        if "National" in cle:
            m = re.search(r"\d+", td.get_text())
            if m:
                numero = int(m.group())
            break

    type_ = None
    if "Type" in vitals:
        liens = vitals["Type"].find_all("a")
        if liens:
            type_ = "/".join(a.get_text(strip=True) for a in liens)
        else:
            type_ = vitals["Type"].get_text(strip=True)

    taille = poids = None
    if "Height" in vitals:
        m = re.search(r"([\d.]+)\s*m", vitals["Height"].get_text())
        if m:
            taille = float(m.group(1))
    if "Weight" in vitals:
        m = re.search(r"([\d.]+)\s*kg", vitals["Weight"].get_text())
        if m:
            poids = float(m.group(1))

    return {
        "numero": numero,
        "nom": nom,
        "type": type_,
        "generation": extraire_generation(texte),
        "taille_m": np.nan if taille is None else taille,
        "poids_kg": np.nan if poids is None else poids,
        "image": image,
        "texte": texte,
    }


def construire_df(adresses, html_dir=common.HTML_DIR, images_dir=common.IMAGES_DIR,
                  delai=common.DELAI_ENTRE_REQUETES, progression=None):
    """Une ligne par Pokémon ; les fiches en échec sont sautées et renvoyées.

    `progression`, si fourni, est appelé avec (i, total) à chaque fiche
    (utilisé par app.py pour la barre de progression).
    Renvoie (df, liste_echecs).
    """
    lignes, echecs = [], []
    for i, url in enumerate(adresses, 1):
        fiche = extraire_fiche(url, html_dir=html_dir, images_dir=images_dir, delai=delai)
        if fiche is None:
            echecs.append(url)
            print(f"[{i}/{len(adresses)}] {url} -> ÉCHEC")
        else:
            lignes.append(fiche)
            print(f"[{i}/{len(adresses)}] {url} -> {fiche['nom']}")
        if progression is not None:
            progression(i, len(adresses))
    return pd.DataFrame(lignes), echecs


def main(argv=None):
    p = argparse.ArgumentParser(description="Agent collecte : scraping de pokemondb.net (cache disque, 2 s entre requêtes).")
    p.add_argument("--n", type=int, default=60, help="nombre de Pokémon à collecter (défaut: 60)")
    p.add_argument("--data-dir", default=str(common.DATA_DIR), help="dossier de cache (data/)")
    p.add_argument("--html-dir", default=None, help="dossier des pages HTML (défaut: <data-dir>/html)")
    p.add_argument("--images-dir", default=None, help="dossier des images (défaut: <data-dir>/images)")
    p.add_argument("--delai", type=float, default=common.DELAI_ENTRE_REQUETES,
                   help="délai entre requêtes en secondes (robots.txt impose 2)")
    p.add_argument("--csv", default=None, help="chemin CSV de sortie (optionnel)")
    p.add_argument("--force", action="store_true", help="écraser le CSV de sortie s'il existe")
    args = p.parse_args(argv)

    data_dir = Path(args.data_dir)
    html_dir = Path(args.html_dir) if args.html_dir else data_dir / "html"
    images_dir = Path(args.images_dir) if args.images_dir else data_dir / "images"

    adresses = liste_pokemon(html_dir=html_dir, delai=args.delai)
    print(f"{len(adresses)} fiches listées sur {common.PAGE_LISTE}")
    if not adresses:
        raise SystemExit(1)
    choix = choisir(adresses, args.n)
    print(f"{len(choix)} fiches choisies (espacement régulier)")
    df, echecs = construire_df(choix, html_dir=html_dir, images_dir=images_dir, delai=args.delai)
    print(f"{len(df)} fiches collectées, {len(echecs)} échec(s)")
    if args.csv:
        try:
            from . import export
        except ImportError:
            import export
        chemin = export.exporter_csv(df, args.csv, force=args.force)
        print(f"CSV brut écrit : {chemin}")
    return df, echecs


if __name__ == "__main__":
    main()
