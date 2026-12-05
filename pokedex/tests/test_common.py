"""Tests de scripts/common.py : cache disque et gestion d'erreurs HTTP (réseau bloqué)."""
import requests

from scripts import common


def test_nom_depuis_url():
    assert common.nom_depuis_url("https://pokemondb.net/pokedex/bulbasaur") == "bulbasaur"
    assert common.nom_depuis_url("https://pokemondb.net/pokedex/bulbasaur/") == "bulbasaur"


def test_recuperer_page_cache_sans_requete(tmp_path):
    """Si le fichier existe, aucune requête n'est faite (le fixture autouse bloque le réseau)."""
    f = tmp_path / "all.html"
    f.write_text("<html>cache</html>", encoding="utf-8")
    assert common.recuperer_page("https://pokemondb.net/pokedex/all", f, delai=0) == "<html>cache</html>"


def test_demander_statut_non_200(monkeypatch, capsys):
    class FakeReponse:
        status_code = 404
    monkeypatch.setattr(common.requests, "get", lambda *a, **k: FakeReponse())
    assert common.demander("https://pokemondb.net/pokedex/pasdepokemon", delai=0) is None
    assert "404" in capsys.readouterr().out


def test_demander_erreur_reseau(monkeypatch, capsys):
    def _ko(*a, **k):
        raise requests.ConnectionError("pas de réseau")
    monkeypatch.setattr(common.requests, "get", _ko)
    assert common.demander("https://pokemondb.net/", delai=0) is None
    assert "Erreur de requête" in capsys.readouterr().out


def test_demander_succès(monkeypatch):
    class FakeReponse:
        status_code = 200
        text = "ok"
    monkeypatch.setattr(common.requests, "get", lambda *a, **k: FakeReponse())
    r = common.demander("https://pokemondb.net/", delai=0)
    assert r is not None and r.status_code == 200
