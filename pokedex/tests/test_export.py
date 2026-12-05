"""Tests de scripts/export.py : écriture CSV et protection anti-écrasement."""
import pandas as pd
import pytest

from scripts import export


def test_export_ecrit_csv_exact(tmp_path, df_exemple):
    cible = tmp_path / "out.csv"
    chemin = export.exporter_csv(df_exemple, cible)
    assert chemin == cible
    relu = pd.read_csv(cible)
    assert len(relu) == len(df_exemple)
    assert "numero" in relu.columns and "couleurs" in relu.columns
    # pas d'index pandas dans le fichier
    assert open(cible, encoding="utf-8").readline().startswith("numero,nom,type")


def test_export_refuse_ecrasement_sans_confirmation(tmp_path, df_exemple):
    cible = tmp_path / "out.csv"
    export.exporter_csv(df_exemple, cible)
    with pytest.raises(FileExistsError):
        export.exporter_csv(df_exemple, cible, force=False)
    # le fichier original est intact
    assert len(pd.read_csv(cible)) == len(df_exemple)


def test_export_force_ecrase(tmp_path, df_exemple):
    cible = tmp_path / "out.csv"
    export.exporter_csv(df_exemple, cible)
    chemin = export.exporter_csv(df_exemple.head(1), cible, force=True)
    assert len(pd.read_csv(chemin)) == 1


def test_proposer_alternatif_horodate(tmp_path, df_exemple):
    cible = tmp_path / "out.csv"
    export.exporter_csv(df_exemple, cible)
    alt = export.proposer_alternatif(cible)
    assert alt != cible
    assert alt.suffix == ".csv"
    assert alt.stem.startswith("out-")
