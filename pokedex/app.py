"""Pokédex interactif — interface Streamlit (point d'entrée unique).

L'interface n'orchestre que : tout le travail concret (scraping, nettoyage,
couleurs, graphiques, export CSV) est exécuté par les scripts indépendants du
dossier `scripts/`, pilotés par les agents définis dans `.vibe/agents/` et
documentés dans `.vibe/skills/` et le README.md.

Lancement : streamlit run app.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

RACINE = Path(__file__).resolve().parent
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from scripts import analyze, collect, common, export, visualize  # noqa: E402

st.set_page_config(page_title="Pokédex agentique", layout="wide")
st.title("Pokédex agentique")
st.caption(
    "Interface Streamlit seule : chaque étape est réalisée par un script de `scripts/`, "
    "piloté par un agent (`.vibe/agents/`). Aucune donnée n'est traitée directement par le LLM."
)

with st.sidebar:
    st.header("Paramètres")
    n = st.slider("Nombre de Pokémon à collecter", min_value=5, max_value=100, value=60)
    delai = st.number_input(
        "Délai entre deux requêtes (s)",
        min_value=2.0,
        value=float(common.DELAI_ENTRE_REQUETES),
        step=0.5,
        help="robots.txt de pokemondb.net impose Crawl-delay: 2",
    )
    data_dir = Path(st.text_input("Dossier de cache (data)", value=str(common.DATA_DIR)))
    utiliser_cache_dm = st.checkbox(
        "Réutiliser le cache existant du DM (../data)",
        value=False,
        help="Les pages HTML et images déjà téléchargées sont relues localement, jamais re-téléchargées.",
    )
    if utiliser_cache_dm:
        html_dir = (RACINE.parent / "data").resolve()
        images_dir = (RACINE.parent / "data" / "images").resolve()
    else:
        html_dir = data_dir / "html"
        images_dir = data_dir / "images"
    st.info(f"Pages HTML : `{html_dir}`\n\nImages : `{images_dir}`")

if "df" not in st.session_state:
    st.session_state.df = None
if "echecs" not in st.session_state:
    st.session_state.echecs = []

with st.expander("Charger un CSV existant (sans scraping)"):
    chemin_csv = st.text_input("Chemin du CSV", value=str((RACINE.parent / "pokemon.csv").resolve()))
    if st.button("Charger ce CSV"):
        try:
            st.session_state.df = pd.read_csv(chemin_csv)
            st.session_state.echecs = []
            st.success(f"{len(st.session_state.df)} lignes chargées depuis `{chemin_csv}`")
        except Exception as e:
            st.error(f"Lecture impossible : {e}")

# ---------------------------------------------------------------- 1. collecte
st.header("1. Collecte — agent `collecte` (`scripts/collect.py`)")
st.write("Cache disque : un fichier déjà présent n'est jamais re-téléchargé.")
if st.button("Lancer la collecte", type="primary"):
    barre = st.progress(0, text="Collecte en cours…")
    try:
        adresses = collect.liste_pokemon(html_dir=html_dir, delai=delai)
    except Exception as e:
        st.error(f"Erreur pendant la collecte : {e}")
        adresses = []
    if not adresses:
        st.error("La liste des Pokémon n'a pas pu être récupérée (voir les messages dans le terminal).")
    else:
        choix = collect.choisir(adresses, n)
        st.info(f"{len(choix)} fiches choisies parmi {len(adresses)} (espacement régulier).")

        def maj(i, total):
            barre.progress(i / total, text=f"Collecte {i}/{total}…")

        df, echecs = collect.construire_df(
            choix, html_dir=html_dir, images_dir=images_dir, delai=delai, progression=maj
        )
        barre.empty()
        st.session_state.df = df
        st.session_state.echecs = echecs
        if echecs:
            st.warning(f"{len(echecs)} fiche(s) en échec : {', '.join(echecs)}")
        st.success(f"{len(df)} fiches collectées.")

if st.session_state.df is not None:
    st.dataframe(st.session_state.df.drop(columns=["texte"], errors="ignore").head(30))

# ---------------------------------------------------------------- 2. analyse
st.header("2. Analyse — agent `analyse` (`scripts/analyze.py`)")
if st.session_state.df is None:
    st.info("Collecte d'abord des données (étape 1) ou charge un CSV existant.")
else:
    if st.button("Nettoyer, valider et calculer les couleurs"):
        df = analyze.nettoyer_df(st.session_state.df)
        ok, erreurs = analyze.valider_df(df)
        if not ok:
            st.error("Validation échouée : " + " ; ".join(erreurs))
        else:
            st.success(f"Schéma validé ({len(df)} lignes après nettoyage).")
        df, manquantes = analyze.ajouter_couleurs(df)
        if manquantes:
            st.warning(f"Couleurs non calculées pour : {', '.join(map(str, manquantes))}")
        ok, erreurs = analyze.valider_df(df, besoin_couleurs=True)
        if ok:
            st.session_state.df = df
            st.success("Colonne `couleurs` ajoutée et validée.")
        else:
            st.error("Validation échouée après ajout des couleurs : " + " ; ".join(erreurs))
    if "couleurs" in st.session_state.df.columns:
        st.dataframe(st.session_state.df[["numero", "nom", "type", "generation", "couleurs"]])

# ---------------------------------------------------------------- 3. visualisation
st.header("3. Visualisations — `scripts/visualize.py`")
if st.session_state.df is None:
    st.info("Aucune donnée à visualiser pour l'instant.")
else:
    df = st.session_state.df
    ok, erreurs = analyze.valider_df(df, besoin_couleurs=("couleurs" in df.columns))
    if not ok:
        st.error("Données non valides : les graphiques sont bloqués. " + " ; ".join(erreurs))
    else:
        options = list(visualize.GRAPHES) + ["Palette de couleurs par type"]
        choix_g = st.selectbox("Graphique", options)
        try:
            if choix_g == "Palette de couleurs par type":
                types_dispo = sorted({t for v in df["type"].dropna() for t in str(v).split("/")})
                type_choisi = st.selectbox("Type", types_dispo)
                nb = st.slider("Nombre de Pokémon affichés", 1, 12, 6)
                fig = visualize.fig_palette_type(df, type_choisi, n=nb)
            else:
                fig = visualize.GRAPHES[choix_g](df)
            st.pyplot(fig)
        except ValueError as e:
            st.error(f"Graphique impossible : {e}")

# ---------------------------------------------------------------- 4. export
st.header("4. Export CSV — agent `export` (`scripts/export.py`)")
if st.session_state.df is not None:
    nom_fichier = st.text_input("Nom du fichier d'export", value="pokedex.csv")
    ecraser = st.checkbox("Je confirme l'écrasement si le fichier existe déjà", value=False)
    if st.button("Exporter en CSV"):
        cible = (common.EXPORTS_DIR / nom_fichier).resolve()
        try:
            chemin = export.exporter_csv(st.session_state.df, cible, force=ecraser)
            st.success(f"Export écrit : `{chemin}`")
            st.download_button(
                "Télécharger le CSV",
                data=chemin.read_bytes(),
                file_name=chemin.name,
                mime="text/csv",
            )
        except FileExistsError as e:
            st.warning(f"{e} Coche la case de confirmation pour écraser, ou choisis un autre nom.")
else:
    st.info("Aucune donnée à exporter pour l'instant.")

st.caption(
    "Architecture agentique documentée dans README.md : coordinateur -> collecte -> analyse -> export, "
    "skills dans .vibe/skills/, agents dans .vibe/agents/."
)
