"""Tests de scripts/visualize.py : les figures sont produites sur données valides,
et bloquées (ValueError) sur données invalides."""
import matplotlib

matplotlib.use("Agg")
from matplotlib.figure import Figure
import pytest

from scripts import visualize


def test_fig_types(df_exemple):
    assert isinstance(visualize.fig_types(df_exemple), Figure)


def test_fig_generations(df_exemple):
    assert isinstance(visualize.fig_generations(df_exemple), Figure)


def test_fig_regression(df_exemple):
    assert isinstance(visualize.fig_regression(df_exemple), Figure)


def test_fig_taille_generation(df_exemple):
    assert isinstance(visualize.fig_taille_generation(df_exemple), Figure)


def test_fig_palette_type(df_exemple):
    assert isinstance(visualize.fig_palette_type(df_exemple, "Fire", n=1), Figure)


def test_fig_palette_couleurs_en_chaine(df_exemple):
    """Couleurs relues d'un CSV (chaînes) : la palette doit quand même fonctionner."""
    df = df_exemple.copy()
    df["couleurs"] = df["couleurs"].astype(str)
    assert isinstance(visualize.fig_palette_type(df, "Psychic", n=1), Figure)


def test_fig_refuse_df_invalide(df_exemple):
    with pytest.raises(ValueError):
        visualize.fig_types(df_exemple.drop(columns=["nom"]))


def test_palette_type_inconnu(df_exemple):
    with pytest.raises(ValueError):
        visualize.fig_palette_type(df_exemple, "Acier", n=2)
