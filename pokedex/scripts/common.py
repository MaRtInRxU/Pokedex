"""Constantes et utilitaires communs : requêtes HTTP et cache disque.

Règle d'or du site pokemondb.net (robots.txt : `Crawl-delay: 2`) :
au moins 2 secondes entre deux requêtes HTTP, matérialisées par
`DELAI_ENTRE_REQUETES` et appliquées dans `demander()`.
"""
from __future__ import annotations

import time
from pathlib import Path

import requests

BASE_URL = "https://pokemondb.net"
PAGE_LISTE = f"{BASE_URL}/pokedex/all"

# En-tête qui nous identifie (cours 6) ; wget est bloqué par le robots.txt.
USER_AGENT = "DM-Pokemon-Pokedex/1.0 (projet étudiant, Streamlit)"
DELAI_ENTRE_REQUETES = 2.0  # secondes, imposé par robots.txt (Crawl-delay: 2)
TIMEOUT = 15  # secondes

RACINE = Path(__file__).resolve().parent.parent  # dossier pokedex/
DATA_DIR = RACINE / "data"
HTML_DIR = DATA_DIR / "html"
IMAGES_DIR = DATA_DIR / "images"
EXPORTS_DIR = RACINE / "exports"


def assurer_dossier(chemin: Path) -> Path:
    """Crée le dossier (et ses parents) s'il n'existe pas."""
    chemin = Path(chemin)
    chemin.mkdir(parents=True, exist_ok=True)
    return chemin


def nom_depuis_url(url: str) -> str:
    """`.../pokedex/bulbasaur` -> `bulbasaur`."""
    return url.rstrip("/").rsplit("/", 1)[-1]


def demander(url: str, stream: bool = False, delai: float = DELAI_ENTRE_REQUETES):
    """Envoie une requête GET après avoir attendu `delai` secondes.

    Renvoie la réponse `r` si le code est 200, sinon affiche le code et
    l'URL et renvoie `None`. Toute erreur réseau renvoie aussi `None`.
    """
    time.sleep(delai)
    try:
        r = requests.get(
            url,
            headers={"User-Agent": USER_AGENT},
            timeout=TIMEOUT,
            stream=stream,
        )
    except requests.RequestException as e:
        print(f"Erreur de requête pour {url} : {e}")
        return None
    if r.status_code != 200:
        print(f"Échec ({r.status_code}) pour {url}")
        return None
    return r


def recuperer_page(url: str, chemin: Path, delai: float = DELAI_ENTRE_REQUETES):
    """Renvoie le HTML de `url` sous forme de texte, avec cache disque.

    Si `chemin` existe déjà, son contenu est renvoyé sans aucune requête.
    Sinon la page est téléchargée, écrite dans `chemin`, puis renvoyée.
    Renvoie `None` en cas d'échec.
    """
    chemin = Path(chemin)
    if chemin.exists():
        return chemin.read_text(encoding="utf-8")
    r = demander(url, stream=False, delai=delai)
    if r is None:
        return None
    assurer_dossier(chemin.parent)
    chemin.write_text(r.text, encoding="utf-8")
    return r.text
