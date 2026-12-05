"""Fixtures communes : aucun test ne touche au réseau."""
import shutil
from pathlib import Path

import pandas as pd
import pytest
import requests
from PIL import Image

from scripts import common

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(autouse=True)
def pas_de_reseau(monkeypatch):
    """Bloque tout appel HTTP réel pendant les tests."""
    def _interdit(*args, **kwargs):
        raise requests.RequestException("réseau interdit pendant les tests")
    monkeypatch.setattr(common.requests, "get", _interdit)


@pytest.fixture
def html_dir(tmp_path):
    """Cache HTML local avec les fixtures all.html et bulbasaur.html."""
    d = tmp_path / "html"
    d.mkdir()
    shutil.copy(FIXTURES / "all.html", d / "all.html")
    shutil.copy(FIXTURES / "bulbasaur.html", d / "bulbasaur.html")
    return d


@pytest.fixture
def images_dir(tmp_path):
    """Cache images local avec une image PNG générée (rouge uni)."""
    d = tmp_path / "images"
    d.mkdir()
    Image.new("RGB", (40, 40), (200, 30, 30)).save(d / "bulbasaur.png")
    return d


@pytest.fixture
def df_exemple(images_dir):
    """DataFrame valide de 3 Pokémon (avec couleurs valides)."""
    img = str(images_dir / "bulbasaur.png")
    return pd.DataFrame([
        {"numero": 1, "nom": "Bulbasaur", "type": "Grass/Poison", "generation": 1,
         "taille_m": 0.7, "poids_kg": 6.9, "image": img,
         "texte": "Bulbasaur is a Grass/Poison type Pokémon introduced in Generation 1.",
         "couleurs": [[200, 30, 30]]},
        {"numero": 6, "nom": "Charizard", "type": "Fire/Flying", "generation": 1,
         "taille_m": 1.7, "poids_kg": 90.5, "image": img,
         "texte": "Charizard is a Fire/Flying type Pokémon introduced in Generation 1.",
         "couleurs": [[220, 120, 20], [40, 40, 60]]},
        {"numero": 150, "nom": "Mewtwo", "type": "Psychic", "generation": 1,
         "taille_m": 2.0, "poids_kg": 122.0, "image": img,
         "texte": "Mewtwo is a Psychic type Pokémon introduced in Generation 1.",
         "couleurs": [[180, 160, 220]]},
    ])
