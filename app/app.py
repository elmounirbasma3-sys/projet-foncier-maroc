"""
Application Streamlit — Estimation du prix du foncier et des terrains au Maroc
Projet Data Science (Sujet 10) : Prix du foncier et des terrains en périphérie urbaine
"""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import joblib
import folium
from streamlit_folium import st_folium
import streamlit as st

# ── Configuration de la page ─────────────────────────────────────────────────
st.set_page_config(
    page_title="Foncier Maroc — Estimation & Carte",
    page_icon="🗺️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

APP_DIR = Path(__file__).resolve().parent
BASE_DIR = APP_DIR.parent
DOCS_DIR = BASE_DIR / "docs"
IMG_DIR = DOCS_DIR / "images"
MODELS_DIR = BASE_DIR / "models"

st.markdown("""
<style>
  .block-container { padding-top: 1.5rem; padding-bottom: 2rem; max-width: 1280px; }
  .hero {
    background: linear-gradient(135deg, #2D2926 0%, #4A3B31 60%, #BD582C 100%);
    color: #FAF7F2; padding: 1.4rem 1.8rem; border-radius: 14px; margin-bottom: 1.2rem;
  }
  .hero h1 { margin: 0; font-size: 1.75rem; font-weight: 700; color: #FAF7F2; }
  .hero p { margin: 0.35rem 0 0 0; font-size: 0.96rem; opacity: 0.92; }
  .kpi-card {
    background: #FAF7F2; border: 1px solid #E4DDD2; border-left: 4px solid #BD582C;
    padding: 0.9rem 1.1rem; border-radius: 10px; height: 100%;
  }
  .kpi-label { font-size: 0.80rem; color: #6B6258; text-transform: uppercase; letter-spacing: 0.04em; }
  .kpi-value { font-size: 1.55rem; font-weight: 700; color: #2D2926; margin-top: 0.15rem; }
  .kpi-sub { font-size: 0.82rem; color: #637052; margin-top: 0.15rem; }
  .badge-note {
    background: #F4EFE7; border: 1px solid #E4DDD2; border-radius: 8px;
    padding: 0.7rem 1rem; font-size: 0.86rem; color: #4A433B;
  }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <h1>Prix du foncier &amp; des terrains au Maroc</h1>
  <p>Estimation indicative par apprentissage automatique (Avito &amp; Mubawab) · Cartographie interactive &amp; suivi spatial</p>
</div>
""", unsafe_allow_html=True)


# ── Chargement avec cache ────────────────────────────────────────────────────
@st.cache_resource
def load_model():
    return joblib.load(APP_DIR / "modele.joblib")


@st.cache_data
def load_data():
    lieux = pd.read_csv(APP_DIR / "lieux.csv")
    annonces = pd.read_csv(APP_DIR / "annonces.csv")
    for c in ("ville_clean", "quartier", "vocation", "zoning", "statut_juridique", "source"):
        if c in annonces.columns:
            annonces[c] = annonces[c].fillna("Inconnu").astype(str)
    for c in ("ville_clean", "quartier", "ville_ref", "vocation"):
        if c in lieux.columns:
            lieux[c] = lieux[c].fillna("Inconnu").astype(str)
    return lieux, annonces


bundle = load_model()
modele = bundle["modele"]
FEATURES = bundle["features"]
cat_choices = bundle["cat_choices"]
q_bas, q_haut = bundle["q_bas"], bundle["q_haut"]
metriques = bundle["metriques"]
nom_modele = bundle["nom"]

lieux, annonces = load_data()


def prix_to_color(p):
    """Couleur log-échelle du prix au m² (sage = bas, ocre = moyen, terracotta = élevé)."""
    if p < 500:
        return "#4B7F52"
    if p < 1500:
        return "#8AB07D"
    if p < 3500:
        return "#E09F3E"
    if p < 8000:
        return "#BD582C"
    return "#7A1C1C"


def kpi_html(label, value, sub=""):
    return f"""
    <div class="kpi-card">
      <div class="kpi-label">{label}</div>
      <div class="kpi-value">{value}</div>
      <div class="kpi-sub">{sub}</div>
    </div>
    """


# ── Onglets principaux ───────────────────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs([
    "Estimateur de prix",
    "Carte interactive",
    "Modèle & SHAP",
    "Méthodologie & Limites",
])


# ═════════════════════════════════════════════════════════════════════════════
# ONGLET 1 : ESTIMATEUR
# ═════════════════════════════════════════════════════════════════════════════
with tab1:
    st.subheader("Estimer le prix d'un terrain")
    col_form, col_res = st.columns([1.05, 1.15], gap="large")

    with col_form:
        villes = sorted(lieux["ville_clean"].unique().tolist())
        idx_casa = villes.index("casablanca") if "casablanca" in villes else 0
        ville = st.selectbox("Ville", villes, index=idx_casa, format_func=lambda v: v.replace("_", " ").title())

        quartiers_ville = sorted(lieux.loc[lieux["ville_clean"] == ville, "quartier"].unique().tolist())
        quartier = st.selectbox("Quartier / secteur", quartiers_ville)

        row_lieu = lieux[(lieux["ville_clean"] == ville) & (lieux["quartier"] == quartier)].iloc[0]

        c1, c2 = st.columns(2)
        with c1:
            superficie = st.number_input("Superficie (m²)", min_value=50, max_value=100_000, value=300, step=50)
        with c2:
            zoning_opts = cat_choices.get("zoning", ["Inconnu", "Villa", "Immeuble", "Maison", "Agricole", "Industriel"])
            zoning = st.selectbox("Zonage", zoning_opts, index=zoning_opts.index("Villa") if "Villa" in zoning_opts else 0)

        c3, c4 = st.columns(2)
        with c3:
            voc_opts = sorted(annonces["vocation"].unique().tolist())
            voc_def = str(row_lieu["vocation"]) if str(row_lieu["vocation"]) in voc_opts else voc_opts[0]
            vocation = st.selectbox("Vocation spatiale", voc_opts, index=voc_opts.index(voc_def))
        with c4:
            statut_opts = cat_choices.get("statut_juridique", ["Titre foncier", "Non precise", "Melkia / Autre"])
            statut = st.selectbox("Statut juridique", statut_opts, index=0)

        c5, c6 = st.columns(2)
        with c5:
            vendeur_opts = cat_choices.get("type_vendeur", ["Inconnu", "PRIVATE", "STORE"])
            type_vendeur = st.selectbox("Type de vendeur", vendeur_opts, index=0)
        with c6:
            src_opts = cat_choices.get("source", ["avito", "mubawab"])
            source = st.selectbox("Plateforme de référence", src_opts, index=0)

        st.markdown("**Caractéristiques du terrain**")
        f1, f2, f3 = st.columns(3)
        with f1:
            kw_route = st.checkbox("Accès route", value=True)
            kw_viabilise = st.checkbox("Viabilisé", value=False)
        with f2:
            kw_lot = st.checkbox("Lotissement / lot", value=False)
            kw_vue = st.checkbox("Vue dégagée / mer", value=False)
        with f3:
            pente_def = float(row_lieu["pente_pct"]) if pd.notna(row_lieu["pente_pct"]) else float(annonces["pente_pct"].median())
            pente_pct = st.number_input("Pente (%)", min_value=0.0, max_value=60.0, value=round(pente_def, 1), step=0.5)

        titre_foncier = int(statut == "Titre foncier")
        melkia = int(statut == "Melkia / Autre")

        # Ligne d'entrée strictement alignée sur FEATURES
        ligne = {
            "latitude": row_lieu["latitude"],
            "longitude": row_lieu["longitude"],
            "titre_foncier": titre_foncier,
            "melkia": melkia,
            "kw_route": int(kw_route),
            "kw_viabilise": int(kw_viabilise),
            "kw_vue": int(kw_vue),
            "kw_lot": int(kw_lot),
            "quartier_missing": int(quartier.lower() == "inconnu"),
            "zoning_missing": int(zoning == "Inconnu"),
            "geo_fallback": int(row_lieu["geo_fallback"]),
            "superficie_m2": float(superficie),
            "desc_length": float(220.0),
            "distance_centre_km": row_lieu["distance_centre_km"],
            "pente_pct": float(pente_pct),
            "ville_clean": ville,
            "ville_ref": str(row_lieu["ville_ref"]),
            "quartier": quartier,
            "vocation": vocation,
            "zoning": zoning,
            "statut_juridique": statut,
            "type_vendeur": type_vendeur,
            "source": source,
        }
        X_in = pd.DataFrame([{c: ligne.get(c, np.nan) for c in FEATURES}])

        pred_log = float(modele.predict(X_in)[0])
        pred_m2 = float(np.expm1(pred_log))
        bas_m2 = float(np.expm1(pred_log + q_bas))
        haut_m2 = float(np.expm1(pred_log + q_haut))
        total = pred_m2 * superficie

    with col_res:
        k1, k2 = st.columns(2)
        with k1:
            st.markdown(kpi_html("Prix estimé au m²", f"{pred_m2:,.0f} MAD/m²".replace(",", " "),
                                 f"Modèle : {nom_modele} (R² test = {metriques['R2']:.3f})"), unsafe_allow_html=True)
        with k2:
            st.markdown(kpi_html("Prix total estimé", f"{total:,.0f} MAD".replace(",", " "),
                                 f"Pour {superficie:,.0f} m²".replace(",", " ")), unsafe_allow_html=True)

        st.write("")
        st.markdown(
            f"<div class='badge-note'><strong>Fourchette indicative (80 %)</strong> : "
            f"de <b>{bas_m2:,.0f}</b> à <b>{haut_m2:,.0f} MAD/m²</b> "
            f"(soit {bas_m2*superficie:,.0f} – {haut_m2*superficie:,.0f} MAD au total). "
            f"Estimation basée sur des <b>prix affichés</b> (et non des transactions notariées).</div>".replace(",", " "),
            unsafe_allow_html=True,
        )

        # Mini-carte + annonces comparables
        lat, lon = row_lieu["latitude"], row_lieu["longitude"]
        comp = annonces[annonces["ville_clean"] == ville].copy()
        if len(comp) > 0:
            comp["ecart_surf"] = (np.log1p(comp["superficie_m2"]) - np.log1p(superficie)).abs()
            comp = comp.sort_values("ecart_surf").head(5)

        if pd.notna(lat) and pd.notna(lon):
            m_mini = folium.Map(location=[lat, lon], zoom_start=12, tiles="OpenStreetMap")
            folium.Marker(
                [lat, lon],
                tooltip=f"Estimation : {pred_m2:,.0f} MAD/m²".replace(",", " "),
                icon=folium.Icon(color="red", icon="home"),
            ).add_to(m_mini)
            for _, r in comp.dropna(subset=["latitude", "longitude"]).iterrows():
                folium.CircleMarker(
                    [r["latitude"], r["longitude"]],
                    radius=6, color="#2D2926", weight=1, fill=True,
                    fill_color=prix_to_color(r["prix_m2"]), fill_opacity=0.85,
                    popup=f"{r['quartier']} | {r['superficie_m2']:.0f} m² | {r['prix_m2']:,.0f} MAD/m²".replace(",", " "),
                ).add_to(m_mini)
            st.write("")
            st_folium(m_mini, height=290, use_container_width=True, returned_objects=[])

        if len(comp) > 0:
            st.markdown("**5 annonces comparables dans la même ville**")
            cols_show = ["quartier", "superficie_m2", "prix_m2", "zoning", "statut_juridique", "source"]
            st.dataframe(
                comp[cols_show].rename(columns={
                    "quartier": "Quartier", "superficie_m2": "Surface (m²)",
                    "prix_m2": "Prix (MAD/m²)", "zoning": "Zonage",
                    "statut_juridique": "Statut", "source": "Source",
                }),
                hide_index=True, width="stretch",
            )


# ═════════════════════════════════════════════════════════════════════════════
# ONGLET 2 : CARTE INTERACTIVE
# ═════════════════════════════════════════════════════════════════════════════
with tab2:
    st.subheader("Carte interactive du marché foncier marocain")
    fc1, fc2, fc3, fc4 = st.columns([1.2, 1, 1, 1.2])
    with fc1:
        f_villes = st.multiselect("Filtrer par ville", sorted(annonces["ville_clean"].unique()), default=[])
    with fc2:
        f_voc = st.multiselect("Vocation", sorted(annonces["vocation"].unique()), default=[])
    with fc3:
        f_zon = st.multiselect("Zonage", sorted(annonces["zoning"].unique()), default=[])
    with fc4:
        precise_only = st.checkbox("Géocodage précis uniquement", value=True)

    p_min, p_max = int(annonces["prix_m2"].min()), int(min(annonces["prix_m2"].max(), 50_000))
    prix_range = st.slider("Plage de prix (MAD/m²)", min_value=p_min, max_value=p_max, value=(p_min, p_max))

    dfa = annonces.dropna(subset=["latitude", "longitude"]).copy()
    if f_villes:
        dfa = dfa[dfa["ville_clean"].isin(f_villes)]
    if f_voc:
        dfa = dfa[dfa["vocation"].isin(f_voc)]
    if f_zon:
        dfa = dfa[dfa["zoning"].isin(f_zon)]
    if precise_only:
        dfa = dfa[dfa["geo_fallback"] == 0]
    dfa = dfa[(dfa["prix_m2"] >= prix_range[0]) & (dfa["prix_m2"] <= prix_range[1])]

    mk1, mk2, mk3, mk4 = st.columns(4)
    mk1.markdown(kpi_html("Annonces affichées", f"{len(dfa):,}".replace(",", " "),
                          f"sur {len(annonces):,} terrains".replace(",", " ")), unsafe_allow_html=True)
    if len(dfa) > 0:
        mk2.markdown(kpi_html("Prix médian", f"{dfa['prix_m2'].median():,.0f} MAD/m²".replace(",", " "), "médiane"), unsafe_allow_html=True)
        mk3.markdown(kpi_html("Prix moyen", f"{dfa['prix_m2'].mean():,.0f} MAD/m²".replace(",", " "), "moyenne"), unsafe_allow_html=True)
        mk4.markdown(kpi_html("Surface médiane", f"{dfa['superficie_m2'].median():,.0f} m²".replace(",", " "), "médiane"), unsafe_allow_html=True)

    st.write("")
    # Échantillonnage plafonné à 1200 points pour garder une carte fluide dans le navigateur
    sample_n = min(len(dfa), 1200)
    dfs = dfa.sample(sample_n, random_state=42) if len(dfa) > sample_n else dfa

    center = [dfs["latitude"].median(), dfs["longitude"].median()] if len(dfs) > 0 else [33.57, -7.59]
    zoom = 9 if f_villes and len(f_villes) == 1 else 6
    m = folium.Map(location=center, zoom_start=zoom, tiles="OpenStreetMap")

    # Overlay Sentinel-2 automatique si des PNG ont été générés localement par notebooks/05_sentinel2_tache_urbaine.ipynb
    idx_path = APP_DIR / "tache_urbaine_index.json"
    if idx_path.exists():
        idx_s2 = json.loads(idx_path.read_text(encoding="utf-8"))
        for pole, meta in idx_s2.items():
            img_p = APP_DIR / meta["file"]
            if img_p.exists():
                folium.raster_layers.ImageOverlay(
                    image=str(img_p), bounds=meta["bounds"], opacity=0.65,
                    name=f"Extension urbaine — {pole.title()} (+{meta['extension_km2']} km²)",
                ).add_to(m)

    for _, r in dfs.iterrows():
        popup_txt = (
            f"<b>{r['ville_clean'].replace('_', ' ').title()} — {r['quartier']}</b><br>"
            f"Prix : <b>{r['prix_m2']:,.0f} MAD/m²</b><br>"
            f"Surface : {r['superficie_m2']:,.0f} m²<br>"
            f"Zonage : {r['zoning']} | Vocation : {r['vocation']}<br>"
            f"Statut : {r['statut_juridique']} ({r['source']})"
        ).replace(",", " ")
        folium.CircleMarker(
            [r["latitude"], r["longitude"]],
            radius=4.5, color=None, fill=True,
            fill_color=prix_to_color(r["prix_m2"]), fill_opacity=0.72,
            popup=folium.Popup(popup_txt, max_width=260),
        ).add_to(m)

    if idx_path.exists():
        folium.LayerControl().add_to(m)

    st_folium(m, height=500, use_container_width=True, returned_objects=[])
    st.caption(
        f"Échelle couleurs : vert (< 500) · vert clair (500–1 500) · ocre (1 500–3 500) · "
        f"terracotta (3 500–8 000) · bordeaux (> 8 000 MAD/m²). "
        f"Affichage : {sample_n} points sur {len(dfa)}."
    )


# ═════════════════════════════════════════════════════════════════════════════
# ONGLET 3 : MODÈLE & SHAP
# ═════════════════════════════════════════════════════════════════════════════
with tab3:
    st.subheader("Performance des modèles & interprétabilité")
    m1, m2, m3, m4 = st.columns(4)
    m1.markdown(kpi_html("Modèle retenu", nom_modele.title(), "sur 4 candidats"), unsafe_allow_html=True)
    m2.markdown(kpi_html("R² (jeu de test)", f"{metriques['R2']:.3f}", "cible : log1p(prix_m2)"), unsafe_allow_html=True)
    m3.markdown(kpi_html("RMSE (log)", f"{metriques['RMSE_log']:.3f}", "validation finale"), unsafe_allow_html=True)
    m4.markdown(kpi_html("MedAPE", f"{metriques['MedAPE_%']:.1f} %", "erreur médiane relative"), unsafe_allow_html=True)

    st.write("")
    comp_path = DOCS_DIR / "comparaison_modeles.csv"
    if comp_path.exists():
        st.markdown("**Tableau comparatif (validation croisée 5 plis)**")
        st.dataframe(pd.read_csv(comp_path, index_col=0).round(3), width="stretch")

    gc1, gc2 = st.columns(2)
    with gc1:
        p = IMG_DIR / "comparaison_modeles.png"
        if p.exists():
            st.image(str(p), caption="Comparaison des 4 modèles et de la baseline", width="stretch")
    with gc2:
        p = IMG_DIR / "evaluation_test.png"
        if p.exists():
            st.image(str(p), caption="Prédictions vs valeurs réelles sur le jeu de test", width="stretch")

    gc3, gc4 = st.columns(2)
    with gc3:
        p = IMG_DIR / "importance_variables.png"
        if p.exists():
            st.image(str(p), caption="Importance par permutation (jeu de test)", width="stretch")
    with gc4:
        p = IMG_DIR / "shap_summary.png"
        if p.exists():
            st.image(str(p), caption="Valeurs SHAP — impact de chaque variable", width="stretch")

    fiche_path = MODELS_DIR / "fiche_modele.md"
    if fiche_path.exists():
        with st.expander("Voir la fiche modèle complète (Model Card)"):
            st.markdown(fiche_path.read_text(encoding="utf-8"))


# ═════════════════════════════════════════════════════════════════════════════
# ONGLET 4 : MÉTHODOLOGIE & LIMITES
# ═════════════════════════════════════════════════════════════════════════════
with tab4:
    st.subheader("Démarche CRISP-DM, couverture Sentinel-2 et limites")
    c_left, c_right = st.columns([1.1, 1])

    with c_left:
        clean_path = DOCS_DIR / "data_cleaning_report.csv"
        if clean_path.exists():
            st.markdown("**Entonnoir de nettoyage (`notebooks/02_data_preparation.ipynb`)**")
            st.dataframe(pd.read_csv(clean_path), hide_index=True, width="stretch")

        st.markdown("""
        **Limites connues & transparence méthodologique**
        - **Prix affichés ≠ prix de transaction** : les données proviennent d'annonces publiques (Avito, Mubawab) et incluent des marges de négociation.
        - **Coupe transversale unique** : la collecte a été réalisée le `2026-12-20` — le modèle ne capture donc pas de tendance temporelle.
        - **Géocodage approché** : ~28,7 % des terrains n'ont pas de quartier géocodé précisément (`geo_fallback=1`) ; aucune distance fictive ne leur est attribuée (`NaN`).
        - **Distance aux routes (`distance_route_km`)** : préparée dans le notebook de modélisation via cache local Overpass/OSM, absente lorsque le cache n'est pas généré.
        - **Sentinel-2 (extension urbaine)** : les indices spectraux `NDBI > 0, NDVI < 0.2, MNDWI < 0` peuvent confondre **sol nu / roche** et bâti en climat semi-aride/aride.
        """)

    with c_right:
        s2_map = IMG_DIR / "sentinel2_couverture_maroc.png"
        if s2_map.exists():
            st.image(str(s2_map), caption="Couverture Sentinel-2 prévue : 12 pôles urbains du Maroc (Nord au Sud)", width="stretch")
        st.markdown(
            "<div class='badge-note'>Exécutez <code>notebooks/05_sentinel2_tache_urbaine.ipynb</code> en local ou sur Colab "
            "pour télécharger les scènes Sentinel-2 L2A (2019 &amp; 2026) : les couches d'extension urbaine "
            "s'afficheront automatiquement sur l'onglet <b>Carte interactive</b>.</div>",
            unsafe_allow_html=True,
        )
