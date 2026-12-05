"""Agent export : sauvegarde des résultats en CSV, sans écrasement non confirmé.

Règle : si le fichier cible existe déjà, `exporter_csv` lève FileExistsError
sauf si `force=True` (CLI : --force ; Streamlit : case de confirmation cochée).
Un nom horodaté est proposé via `proposer_alternatif`.

Usage CLI : python -m scripts.export --input exports/pokedex.csv --output exports/copie.csv [--force]
"""
from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path

import pandas as pd


def proposer_alternatif(chemin):
    """Nom horodaté proposé quand `chemin` existe déjà (ex. out-20260205-143000.csv)."""
    chemin = Path(chemin)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    return chemin.with_name(f"{chemin.stem}-{stamp}{chemin.suffix}")


def exporter_csv(df, chemin, force=False):
    """Écrit `df` en CSV UTF-8 (index=False) et renvoie le chemin écrit.

    N'écrase jamais un fichier existant sans confirmation explicite
    (`force=True`) : lève FileExistsError sinon.
    """
    chemin = Path(chemin)
    if chemin.exists() and not force:
        raise FileExistsError(
            f"{chemin} existe déjà : écrasement refusé sans confirmation. "
            f"Relance avec force=True (CLI: --force), ou choisis un autre nom ; "
            f"proposé : {proposer_alternatif(chemin)}"
        )
    chemin.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(chemin, index=False, encoding="utf-8")
    return chemin


def main(argv=None):
    p = argparse.ArgumentParser(description="Agent export : copie/export d'un CSV sans écrasement non confirmé.")
    p.add_argument("--input", required=True, help="CSV source")
    p.add_argument("--output", required=True, help="CSV destination")
    p.add_argument("--force", action="store_true", help="confirmer l'écrasement si la destination existe")
    args = p.parse_args(argv)
    df = pd.read_csv(args.input)
    chemin = exporter_csv(df, args.output, force=args.force)
    print(f"Export écrit : {chemin} ({len(df)} lignes)")
    return chemin


if __name__ == "__main__":
    main()
