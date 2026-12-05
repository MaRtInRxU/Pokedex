"""Tests de scripts/collect.py sur fixtures locales (aucun appel réseau)."""
from scripts import collect


def test_liste_pokemon_unique_depuis_cache(html_dir):
    urls = collect.liste_pokemon(html_dir=html_dir, delai=0)
    assert urls == [
        "https://pokemondb.net/pokedex/bulbasaur",
        "https://pokemondb.net/pokedex/ivysaur",
        "https://pokemondb.net/pokedex/venusaur",
    ]


def test_choisir_espacement_regulier():
    adresses = [f"https://pokemondb.net/pokedex/p{i}" for i in range(1025)]
    choix = collect.choisir(adresses, 5)
    assert len(choix) == 5
    assert choix[0].endswith("/p0")
    assert choix[-1].endswith("/p1024")


def test_page_depuis_cache(html_dir):
    soup = collect.page("https://pokemondb.net/pokedex/bulbasaur", html_dir=html_dir, delai=0)
    assert soup is not None
    assert soup.find("h1").get_text(strip=True) == "Bulbasaur"


def test_page_inconnue_sans_cache(html_dir):
    """Page absente du cache + réseau bloqué -> None (pas d'exception)."""
    assert collect.page("https://pokemondb.net/pokedex/inconnu", html_dir=html_dir, delai=0) is None


def test_extraire_texte_p_directs_seulement(html_dir):
    soup = collect.page("https://pokemondb.net/pokedex/bulbasaur", html_dir=html_dir, delai=0)
    texte = collect.extraire_texte(soup)
    assert "Generation 1" in texte
    assert "imbriqué" not in texte  # le <p> dans <div> est exclu


def test_extraire_generation():
    assert collect.extraire_generation("... introduced in Generation 1. ...") == 1
    assert collect.extraire_generation("texte sans génération") is None


def test_extraire_fiche(html_dir, images_dir):
    fiche = collect.extraire_fiche(
        "https://pokemondb.net/pokedex/bulbasaur",
        html_dir=html_dir, images_dir=images_dir, delai=0,
    )
    assert fiche["numero"] == 1
    assert fiche["nom"] == "Bulbasaur"
    assert fiche["type"] == "Grass/Poison"
    assert fiche["generation"] == 1
    assert fiche["taille_m"] == 0.7
    assert fiche["poids_kg"] == 6.9
    # image déjà en cache : pas de téléchargement, chemin renvoyé tel quel
    assert fiche["image"] == str(images_dir / "bulbasaur.png")


def test_construire_df_saute_les_echecs(html_dir, images_dir):
    adresses = [
        "https://pokemondb.net/pokedex/bulbasaur",
        "https://pokemondb.net/pokedex/inconnu",
    ]
    df, echecs = collect.construire_df(adresses, html_dir=html_dir, images_dir=images_dir, delai=0)
    assert len(df) == 1
    assert df.iloc[0]["nom"] == "Bulbasaur"
    assert echecs == ["https://pokemondb.net/pokedex/inconnu"]
