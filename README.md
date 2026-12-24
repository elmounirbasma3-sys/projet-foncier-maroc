# Projet Foncier Maroc — Prix des terrains en périphérie urbaine

**Capstone Project Data Science & GIS (Sujet 10 — EHTP 2A)**  
Objectif : collecter, comprendre, préparer, modéliser et déployer un estimateur du **prix au m² (`MAD/m²`)** des terrains au Maroc à partir d'annonces **Avito** et **Mubawab**, accompagné d'une cartographie interactive et d'un module **Sentinel-2** d'analyse de l'extension urbaine (2019 → 2026).

---

## Architecture du dépôt

```text
projet-foncier-maroc/
├── notebooks/
│   ├── 01_scraping.ipynb                 # Collecte Avito (__NEXT_DATA__) & Mubawab (HTML)
│   ├── 02_eda.ipynb                      # Compréhension des données & EDA (7 parties, valider, Go/No-Go)
│   ├── 02_data_preparation.ipynb         # Préparation anti-fuite (5 037 × 34, encodage/imputation/RFECV)
│   ├── 04_modelisation_4_modeles.ipynb   # Modélisation (Ridge, Arbre, RF, HistGB) + CV + Permutation + SHAP
│   └── 05_sentinel2_tache_urbaine.ipynb  # Sentinel-2 L2A (2019 vs 2026) : 12 pôles urbains du Maroc (+ grille nationale)
├── src/
│   ├── scraper_avito_complet.py          # Script autonome Avito (multithreadé, référence hors notebook)
│   └── scraper_mubawab.py                # Script autonome Mubawab (anti-détection, référence hors notebook)
├── app/
│   ├── app.py                            # Application web Streamlit + Folium (4 onglets)
│   ├── modele.joblib                     # Pipeline Random Forest final sérialisé
│   ├── lieux.csv                         # Référentiel ville/quartier (lat/lon, distance centre, pente)
│   ├── annonces.csv                      # Données filtrées pour la carte & les comparables
│   └── requirements.txt                  # Dépendances de l'application
├── data/
│   ├── raw/                              # Données brutes + cache de géocodage UTF-8
│   └── processed/
│       ├── terrains_maroc_complet.csv    # 11 259 × 15 (brut fusionné)
│       ├── terrains_analysis_ready.csv   # 5 037 × 34 (propre, non encodé, non imputé)
│       ├── terrains_analysis_ready.parquet
│       └── mapping_villes.json           # 95 villes normalisées ('autre' = 11,5 %)
├── docs/
│   ├── rapport_description.csv           # Synthèse descriptive des variables
│   ├── rapport_qualite.csv               # Audit qualité initial
│   ├── rapport_exploration.csv           # Questions & constats EDA
│   ├── data_cleaning_report.csv          # Entonnoir de nettoyage
│   ├── feature_log.csv                   # Journal d'ingénierie des variables
│   ├── variable_inventory.csv            # Inventaire complet des variables
│   ├── comparaison_modeles.csv           # Scores CV des 4 modèles + baseline
│   └── images/                           # Graphiques EDA, RFECV, SHAP, Sentinel-2
├── models/
│   └── fiche_modele.md                   # Model Card du modèle retenu
├── rapport/
│   └── rapport_final.md                  # Rapport complet CRISP-DM (6 phases, chiffres vérifiés)
└── archive/                              # Itérations exploratoires et exports intermédiaires
```

---

## Résultats clés (reproductibles et vérifiés)

### 1. Collecte & Préparation
- **Collecte brute** : **11 259 annonces** (Avito : 6 687 · Mubawab : 4 572), coupe transversale du `2026-12-20`.
- **Nettoyage (`02_data_preparation.ipynb`)** : 11 259 → **5 037 terrains × 34 variables** (retrait des non-terrains, recherches/locations, doublons inter-sources, prix/surfaces manquants ou hors domaine, correction de 50 erreurs `hectares → m²`, ré-encodage UTF-8 du cache géocodage, 95 villes normalisées, `pente_pct` renseignée pour 60,1 % des terrains).
- **Anti-fuite** : `terrains_analysis_ready.csv` est sauvegardé **non encodé et non imputé** ; le `train_test_split` stratifié est effectué **avant** toute transformation apprise.

### 2. Modélisation (`04_modelisation_4_modeles.ipynb`)
Cible : **`log1p(prix_m2)`** (MAD/m²) · Validation croisée 5 plis (`KFold`) · Séparation stratifiée 80/20 (4 029 train / 1 008 test).

| Modèle | RMSE CV (log) | R² CV | MAE (MAD/m²) | MedAPE (%) |
|---|---:|---:|---:|---:|
| **Forêt aléatoire (retenu)** | **1,065 ± 0,036** | **0,690** | **2 582** | **45,5 %** |
| Gradient boosting (`HistGB`) | 1,075 ± 0,037 | 0,685 | 2 661 | 46,7 % |
| Ridge (`RidgeCV`) | 1,118 ± 0,029 | 0,659 | 2 934 | 53,3 % |
| Arbre (`max_depth=6`) | 1,201 ± 0,040 | 0,607 | 2 899 | 54,2 % |
| Baseline (médiane) | 1,993 ± 0,049 | −0,082 | 4 372 | 83,8 % |

- **Score final sur le jeu de test (ouvert une seule fois)** : `R² = 0,685`, `RMSE_log = 1,076`, `MAE_MAD_m2 = 2 846 MAD/m²`, `MedAPE = 45,5 %`.
- **Top variables (SHAP & permutation)** : `superficie_m2`, **`zoning` (`Agricole`)**, `latitude`, `ville_ref_casablanca`, `ville_clean_casablanca`, `longitude`.

---

## Lancer l'application Streamlit

```bash
pip install -r app/requirements.txt
streamlit run app/app.py
```

## Exécuter le notebook Sentinel-2 (avec connexion internet)

Ouvrir `notebooks/05_sentinel2_tache_urbaine.ipynb` en local ou sur Google Colab, décommenter la ligne `%pip install -q pystac-client rasterio matplotlib pillow pandas numpy` et exécuter les cellules.  
Deux modes sont disponibles :
- `MODE = "poles"` (par défaut) : **12 pôles urbains** couvrant l'ensemble du Maroc du Nord au Sud à ~20 m (Tanger, Tétouan, Oujda, Fès, Meknès, Rabat-Salé-Témara, Grand Casablanca, El Jadida, Béni Mellal, Marrakech, Agadir, Laâyoune).
- `MODE = "national_grid"` : grille nationale tuilée à ~200 m.

Les couches générées (`app/tache_urbaine/*.png` + `app/tache_urbaine_index.json`) s'affichent automatiquement en superposition dans l'onglet **Carte interactive** de l'application.

---

## Limites connues
- **Prix affichés ≠ prix de transaction** (marges de négociation non observées).
- **Coupe transversale unique** (`2026-12-20`) : pas de modélisation de tendance temporelle.
- **Géocodage approché** sur ~28,7 % des terrains (`geo_fallback=1`, distances laissées à `NaN`).
- **`distance_route_km`** calculée uniquement si le cache local Overpass `data/raw/routes_osm.json` est présent.
- **Sentinel-2 (`NDBI`, `NDVI`, `MNDWI`)** : risque de confusion entre sol nu/roche et bâti en climat semi-aride/aride.
