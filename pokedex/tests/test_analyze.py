"""Tests de scripts/analyze.py : couleurs, nettoyage, validation."""
import pandas as pd
import pytest
from PIL import Image

from scripts import analyze


def test_couleurs_image_solide(tmp_path):
    f = tmp_path / "rouge.png"
    Image.new("RGB", (60, 60), (200, 30, 30)).save(f)
    assert analyze.couleurs_principales(f) == [[200, 30, 30]]


def test_couleurs_fond_blanc_exclu(tmp_path):
    f = tmp_path / "blanc.png"
    Image.new("RGB", (60, 60), (255, 255, 255)).save(f)
    assert analyze.couleurs_principales(f) == []


def test_valider_df_ok(df_exemple):
    ok, erreurs = analyze.valider_df(df_exemple, besoin_couleurs=True)
    assert ok, erreurs


def test_valider_df_colonne_manquante(df_exemple):
    ok, erreurs = analyze.valider_df(df_exemple.drop(columns=["type"]))
    assert not ok
    assert any("type" in e for e in erreurs)


def test_valider_df_couleurs_invalides(df_exemple):
    df = df_exemple.copy()
    df.loc[0, "couleurs"] = "pas une liste"
    ok, erreurs = analyze.valider_df(df, besoin_couleurs=True)
    assert not ok
    assert any("couleurs" in e for e in erreurs)


def test_valider_df_couleurs_relu_depuis_csv(df_exemple):
    """Relu d'un CSV, `couleurs` est une chaîne : elle doit être acceptée."""
    df = df_exemple.copy()
    df["couleurs"] = df["couleurs"].astype(str)
    ok, erreurs = analyze.valider_df(df, besoin_couleurs=True)
    assert ok, erreurs


def test_valider_df_numero_nan(df_exemple):
    df = df_exemple.copy()
    df.loc[0, "numero"] = None
    ok, erreurs = analyze.valider_df(df)
    assert not ok
    assert any("numero" in e for e in erreurs)


def test_valider_df_vide():
    ok, erreurs = analyze.valider_df(pd.DataFrame())
    assert not ok


def test_nettoyer_df():
    df = pd.DataFrame([
        {"numero": 1, "nom": " Bulbasaur ", "type": "Grass/Poison", "generation": 1,
         "taille_m": 0.7, "poids_kg": 6.9, "image": "x.png", "texte": "t"},
        {"numero": 1, "nom": "Bulbasaur", "type": "Grass/Poison", "generation": 1,
         "taille_m": 0.7, "poids_kg": 6.9, "image": "x.png", "texte": "t"},  # doublon
        {"numero": None, "nom": "Fantome", "type": "Spectre", "generation": 1,
         "taille_m": 1.0, "poids_kg": 1.0, "image": None, "texte": "t"},  # sans numero
    ])
    propre = analyze.nettoyer_df(df)
    assert len(propre) == 1
    assert propre.iloc[0]["nom"] == "Bulbasaur"


def test_types_separes(df_exemple):
    t = analyze.types_separes(df_exemple)
    assert set(t["type"]) == {"Grass", "Poison", "Fire", "Flying", "Psychic"}
    assert len(t) == 5  # 3 Pokémon mais 5 couples (Pokémon, type)


def test_ajouter_couleurs(df_exemple):
    df, manquantes = analyze.ajouter_couleurs(df_exemple.drop(columns=["couleurs"]))
    assert manquantes == []
    assert all(analyze._couleurs_valides(c) for c in df["couleurs"])


def test_ajouter_couleurs_image_absente(df_exemple):
    df = df_exemple.copy()
    df.loc[0, "image"] = "nulle-part.png"
    df, manquantes = analyze.ajouter_couleurs(df.drop(columns=["couleurs"]))
    assert manquantes == ["Bulbasaur"]
    assert df.loc[0, "couleurs"] is None  # pas de couleur inventée
