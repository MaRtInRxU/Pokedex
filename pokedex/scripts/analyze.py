"""Agent analyse : nettoyage, validation du schéma et couleurs dominantes.

- `nettoyer_df` : types propres, chaînes nettoyées, doublons supprimés.
- `valider_df` : vérifie le schéma AVANT toute utilisation (graphiques inclus).
- `couleurs_principales` : 3 couleurs dominantes d'une image (Pillow + NumPy).

Règle : une valeur manquante reste NaN/None, elle n'est jamais inventée.

Usage CLI : python -m scripts.analyze --input exports/pokedex-brut.csv --output exports/pokedex.csv
"""
from __future__ import annotations

import argparse
import ast
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

COLONNES = ["numero", "nom", "type", "generation", "taille_m", "poids_kg", "image", "texte"]


def couleurs_principales(chemin, k=3, n=32, ecart=60, fond=240):
    """Renvoie au plus k couleurs RGB, éloignées les unes des autres, sans le fond blanc.

    - `Image.thumbnail((100, 100))` : miniature pour accélérer le calcul.
    - `quantize(colors=n)` : réduit l'image à n couleurs ; `getcolors()` renvoie
      la liste (nombre de pixels, couleur) ; triée par ordre décroissant, la
      couleur dominante arrive en premier.
    - `c.min() > fond` : ignore les couleurs très claires (fond blanc ~ 255).
    - `np.linalg.norm(c - g) > ecart` pour tout g déjà retenu : la nouvelle
      couleur doit être à distance > ecart de chaque couleur déjà choisie
      (sinon on risquerait 3 variantes du même ton). D'où parfois moins de k couleurs.
    """
    im = Image.open(chemin).convert("RGB")
    im.thumbnail((100, 100))
    comptes = im.quantize(colors=n).convert("RGB").getcolors()
    comptes.sort(reverse=True)
    couleurs = []
    for _nombre, c in comptes:
        c = np.array(c)
        if c.min() > fond:
            continue
        if all(np.linalg.norm(c - g) > ecart for g in couleurs):
            couleurs.append(c)
        if len(couleurs) == k:
            break
    return [c.tolist() for c in couleurs]


def nettoyer_df(df):
    """Nettoie le DataFrame : types numériques forcés, chaînes sans espaces de bout,
    lignes sans numero/nom supprimées, doublons de numero supprimés."""
    df = df.copy()
    for col in ("nom", "type", "texte"):
        if col in df.columns:
            df[col] = df[col].astype("string").str.strip()
    for col in ("numero", "generation", "taille_m", "poids_kg"):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna(subset=[c for c in ("numero", "nom") if c in df.columns])
    if "numero" in df.columns:
        df = df.drop_duplicates(subset=["numero"])
    return df.reset_index(drop=True)


def _couleurs_valides(c):
    """Vrai si `c` est une liste de 1 à 3 triplets RGB entiers entre 0 et 255.

    Accepte aussi la chaîne relue depuis un CSV (ex. "[[143, 207, 179], ...]").
    """
    if c is None or (isinstance(c, float) and np.isnan(c)):
        return False
    if isinstance(c, str):
        try:
            c = ast.literal_eval(c)
        except (ValueError, SyntaxError):
            return False
    if not isinstance(c, (list, tuple)) or len(c) == 0:
        return False
    for rgb in c:
        if not isinstance(rgb, (list, tuple)) or len(rgb) != 3:
            return False
        if not all(isinstance(v, (int, np.integer)) and 0 <= int(v) <= 255 for v in rgb):
            return False
    return True


def valider_df(df, besoin_couleurs=False):
    """Vérifie le schéma du DataFrame avant toute utilisation.

    Renvoie (ok, liste_erreurs). Avec besoin_couleurs=True, exige aussi une
    colonne `couleurs` valide sur chaque ligne.
    """
    if df is None or len(df) == 0:
        return False, ["DataFrame vide ou None"]
    erreurs = []
    manquantes = [c for c in COLONNES if c not in df.columns]
    if manquantes:
        erreurs.append(f"colonnes manquantes : {manquantes}")
    for col in ("numero", "generation", "taille_m", "poids_kg"):
        if col in df.columns and not pd.api.types.is_numeric_dtype(df[col]):
            erreurs.append(f"colonne '{col}' non numérique")
    if "numero" in df.columns and df["numero"].isna().any():
        erreurs.append("des valeurs de 'numero' sont manquantes (NaN)")
    if besoin_couleurs:
        if "couleurs" not in df.columns:
            erreurs.append("colonne 'couleurs' absente")
        else:
            for i, c in enumerate(df["couleurs"]):
                if not _couleurs_valides(c):
                    erreurs.append(f"ligne {i} : 'couleurs' invalide ({c!r})")
                    break
    return (len(erreurs) == 0), erreurs


def ajouter_couleurs(df):
    """Ajoute la colonne `couleurs` calculée depuis chaque image.

    Renvoie (df, liste_des_noms_sans_couleur). Une image absente ou
    illisible donne None : jamais de couleur inventée.
    """
    df = df.copy()
    couleurs, manquantes = [], []
    for _, row in df.iterrows():
        chemin = row.get("image")
        if not chemin or not Path(chemin).exists():
            couleurs.append(None)
            manquantes.append(row.get("nom"))
            continue
        try:
            couleurs.append(couleurs_principales(chemin))
        except Exception as e:
            print(f"Couleurs impossibles pour {chemin} : {e}")
            couleurs.append(None)
            manquantes.append(row.get("nom"))
    df["couleurs"] = couleurs
    return df, manquantes


def types_separes(df):
    """Une ligne par couple (Pokémon, type) : "Grass/Poison" -> 2 lignes."""
    return df.assign(type=df["type"].str.split("/")).explode("type")


def main(argv=None):
    p = argparse.ArgumentParser(description="Agent analyse : nettoyage, validation, couleurs dominantes.")
    p.add_argument("--input", required=True, help="CSV d'entrée (produit par scripts/collect.py)")
    p.add_argument("--output", required=True, help="CSV de sortie")
    p.add_argument("--force", action="store_true", help="écraser le CSV de sortie s'il existe")
    args = p.parse_args(argv)

    try:
        from . import export
    except ImportError:
        import export

    df = nettoyer_df(pd.read_csv(args.input))
    ok, erreurs = valider_df(df)
    if not ok:
        print("Validation échouée :")
        for e in erreurs:
            print(f"  - {e}")
        raise SystemExit(1)
    df, manquantes = ajouter_couleurs(df)
    if manquantes:
        print(f"Couleurs non calculées pour : {manquantes}")
    ok, erreurs = valider_df(df, besoin_couleurs=True)
    if not ok:
        print("Validation échouée après ajout des couleurs :")
        for e in erreurs:
            print(f"  - {e}")
        raise SystemExit(1)
    chemin = export.exporter_csv(df, args.output, force=args.force)
    print(f"CSV analysé écrit : {chemin} ({len(df)} lignes)")
    return df


if __name__ == "__main__":
    main()
