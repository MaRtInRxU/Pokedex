"""Agent visualisation : graphiques matplotlib/seaborn.

Chaque fonction renvoie une `Figure` (titres et axes en français) et valide
le DataFrame AVANT de tracer (analyze.valider_df) : un DataFrame invalide
lève ValueError, aucun graphique n'est produit avec des données douteuses.

Usage CLI : python -m scripts.visualize --input exports/pokedex.csv --fig types --out exports/figs/types.png
"""
from __future__ import annotations

import argparse
import ast
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # rendu sans écran (scripts, tests, serveur)

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from PIL import Image

try:
    from . import analyze
except ImportError:  # exécution directe : python scripts/visualize.py
    import analyze


def _valider(df, besoin_couleurs=False):
    ok, erreurs = analyze.valider_df(df, besoin_couleurs=besoin_couleurs)
    if not ok:
        raise ValueError("DataFrame invalide : " + " ; ".join(erreurs))


def _couleurs_depuis_cellule(c):
    """La colonne `couleurs` peut être une liste ou sa représentation CSV (str)."""
    if isinstance(c, str):
        return ast.literal_eval(c)
    return c


def fig_types(df, top=None):
    """Nombre de Pokémon par type, du plus courant au moins courant."""
    _valider(df)
    comptes = analyze.types_separes(df)["type"].value_counts()
    if top:
        comptes = comptes.head(top)
    fig, ax = plt.subplots(figsize=(10, 5))
    sns.barplot(x=comptes.values, y=comptes.index, ax=ax)
    ax.set_title("Types les plus courants")
    ax.set_xlabel("Nombre de Pokémon")
    ax.set_ylabel("Type")
    fig.tight_layout()
    return fig


def fig_generations(df):
    """Nombre de Pokémon de l'échantillon par génération."""
    _valider(df)
    comptes = df["generation"].value_counts().sort_index()
    fig, ax = plt.subplots(figsize=(7, 4))
    sns.barplot(x=comptes.index.astype(int), y=comptes.values, ax=ax)
    ax.set_title("Nombre de Pokémon par génération")
    ax.set_xlabel("Génération")
    ax.set_ylabel("Nombre de Pokémon")
    fig.tight_layout()
    return fig


def fig_regression(df):
    """Régression du poids selon la taille, en linéaire puis en log10 (1x2)."""
    _valider(df)
    d = df.dropna(subset=["taille_m", "poids_kg"])
    d = d[(d["taille_m"] > 0) & (d["poids_kg"] > 0)]
    if len(d) < 2:
        raise ValueError("Pas assez de points (taille_m, poids_kg) valides pour une régression")
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    sns.regplot(data=d, x="taille_m", y="poids_kg", ax=axes[0])
    axes[0].set_title("Poids en fonction de la taille")
    axes[0].set_xlabel("Taille (m)")
    axes[0].set_ylabel("Poids (kg)")
    sns.regplot(data=d, x=np.log10(d["taille_m"]), y=np.log10(d["poids_kg"]), ax=axes[1])
    axes[1].set_title("Mêmes données en log10")
    axes[1].set_xlabel("log10(taille en m)")
    axes[1].set_ylabel("log10(poids en kg)")
    fig.tight_layout()
    return fig


def fig_taille_generation(df):
    """Distribution de la taille selon la génération (boxplot)."""
    _valider(df)
    d = df.dropna(subset=["generation", "taille_m"])
    fig, ax = plt.subplots(figsize=(8, 4.5))
    sns.boxplot(data=d, x="generation", y="taille_m", ax=ax)
    ax.set_title("Taille des Pokémon selon la génération")
    ax.set_xlabel("Génération")
    ax.set_ylabel("Taille (m)")
    fig.tight_layout()
    return fig


def fig_palette_type(df, type_choisi, n=6):
    """Planche de 2 lignes pour un type : illustrations en haut, couleurs en dessous."""
    _valider(df, besoin_couleurs=True)
    d = df[df["type"].str.contains(type_choisi, case=False, na=False)].head(n)
    if len(d) == 0:
        raise ValueError(f"Aucun Pokémon du type '{type_choisi}' dans les données")
    fig, axes = plt.subplots(2, len(d), figsize=(2 * len(d), 4.5))
    axes = np.asarray(axes).reshape(2, len(d))
    for j, (_, row) in enumerate(d.iterrows()):
        ax_img = axes[0, j]
        chemin = row.get("image")
        if chemin and Path(chemin).exists():
            ax_img.imshow(Image.open(chemin))
        ax_img.axis("off")
        ax_img.set_title(str(row["nom"]), fontsize=9)
        ax_coul = axes[1, j]
        couleurs = _couleurs_depuis_cellule(row["couleurs"])
        if couleurs:
            # 1 ligne de 3 pixels RGB : chaque pixel = une couleur dominante
            ax_coul.imshow(np.array([couleurs], dtype=np.uint8))
        ax_coul.axis("off")
    fig.suptitle(f"Type {type_choisi} : illustrations et couleurs dominantes")
    fig.tight_layout()
    return fig


GRAPHES = {
    "Types les plus courants": fig_types,
    "Pokémon par génération": fig_generations,
    "Régression poids ~ taille": fig_regression,
    "Taille selon la génération": fig_taille_generation,
}

# Slugs acceptés en ligne de commande (--fig types, --fig palette, ...)
CHOIX_CLI = {
    "types": fig_types,
    "generations": fig_generations,
    "regression": fig_regression,
    "taille_generation": fig_taille_generation,
    "palette": "palette",
}


def main(argv=None):
    p = argparse.ArgumentParser(description="Agent visualisation : génère une figure depuis un CSV.")
    p.add_argument("--input", required=True, help="CSV d'entrée (avec colonne couleurs pour la palette)")
    p.add_argument("--fig", default="types", choices=list(CHOIX_CLI))
    p.add_argument("--type", default="Fire", help="type pour --fig palette")
    p.add_argument("--n", type=int, default=6, help="nombre de Pokémon pour --fig palette")
    p.add_argument("--out", required=True, help="fichier image de sortie (png)")
    args = p.parse_args(argv)

    df = pd.read_csv(args.input)
    if args.fig == "palette":
        fig = fig_palette_type(df, args.type, n=args.n)
    else:
        fig = CHOIX_CLI[args.fig](df)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.out, dpi=120, bbox_inches="tight")
    print(f"Figure écrite : {args.out}")
    return fig


if __name__ == "__main__":
    main()
