# Rapport Final — Projet Data Science & SIG (Sujet 10)
## Prix du foncier et des terrains en périphérie urbaine au Maroc

**Équipe (binôme)** : EL MOUNIR Basma & ABERGHAZ Fatima Zahra  
**Institution** : EHTP — 2ᵉ année Génie Informatique et Systèmes (GIS)  
**Date** : 24 décembre 2026  
**Méthodologie** : CRISP-DM (6 phases) · Alignement Labs 3, 4 et Chapitre 5  

---

## Résumé exécutif

Ce projet conçoit, évalue et déploie une chaîne complète d'aide à la décision visant à estimer le **prix au m² (`MAD/m²`)** des terrains au Maroc à partir d'annonces publiques (**Avito.ma** et **Mubawab.ma**), enrichies par géocodage (**OpenStreetMap / Nominatim**), topographie (**pentes Open-Meteo / SRTM**) et protocole d'analyse d'extension urbaine (**Sentinel-2 L2A**, 2019 vs 2026 sur 12 pôles urbains du Maroc).

- **Collecte brute** : **11 259 annonces** (Avito : 6 687 · Mubawab : 4 572), coupe transversale du `2026-12-20`.
- **Jeu propre (`terrains_analysis_ready.csv`)** : **5 037 terrains × 34 variables** (taux de conservation : 44,7 %), sauvegardé **non encodé et non imputé** pour éviter toute fuite de données (*data leakage*).
- **Meilleur modèle** : **Forêt aléatoire (`RandomForestRegressor`)** — validation croisée 5 plis **`R² = 0,690`** (`RMSE_log = 1,065 ± 0,036`, `MedAPE = 45,5 %`) ; score final sur le jeu de test ouvert une seule fois : **`R² = 0,685`** (`RMSE_log = 1,076`, `MAE = 2 846 MAD/m²`, `MedAPE = 45,5 %`).
- **Variables les plus déterminantes (SHAP & permutation)** : `superficie_m2` (#1) et **`zoning` (`cat__zoning_Agricole`, #2)**, suivis par la localisation (`latitude`, `ville_ref_casablanca`, `ville_clean_casablanca`, `longitude`).
- **Déploiement** : application web **Streamlit + Folium** (`app/app.py`) à 4 onglets (estimateur avec fourchette indicative 80 % et comparables, carte interactive filtrable, performance/SHAP, méthodologie & limites).

---

## 1. Phase 1 — Compréhension du métier (*Business Understanding*)

### 1.1 Contexte et problématique
Le marché foncier marocain, particulièrement en périphérie des grandes métropoles, souffre d'une **forte asymétrie d'information** : l'absence de référentiel public consolidé des prix rend difficile l'évaluation objective d'un terrain par les particuliers, promoteurs, banques ou collectivités.

> **Problématique** : *Comment estimer le prix au m² d'un terrain au Maroc à partir de ses caractéristiques attributaires, juridiques et spatiales, tout en rendant les prédictions interprétables et cartographiables ?*

### 1.2 Sources hétérogènes mobilisées
| # | Source | Type | Rôle dans le projet | Statut |
|---|---|---|---|---|
| 1 | **Avito.ma** | Web scraping (`__NEXT_DATA__` Next.js) | Prix, surface, localisation, description, `type_vendeur` | Collecté (6 823 bruts) |
| 2 | **Mubawab.ma** | Web scraping HTML (BeautifulSoup) | Prix, surface, lieu, `zoning`, titre/description | Collecté (4 651 bruts) |
| 3 | **OpenStreetMap / Nominatim** | API géocodage | Coordonnées GPS (`lat`, `lon`) et distance au centre | Intégré (cache UTF-8, 86,1 %) |
| 4 | **Open-Meteo / SRTM** | Modèle numérique d'élévation | Pente locale (`pente_pct`) | Intégré (cache, 60,1 %) |
| 5 | **Sentinel-2 L2A (Earth Search STAC)** | Imagerie satellite (2019 vs 2026) | Extension de la tache urbaine sur 12 pôles du Maroc | Pipeline prêt (à exécuter avec internet) |

> **Distance aux routes (`distance_route_km`)** : le code de calcul par `BallTree` sur cache local Overpass/OSM (`data/raw/routes_osm.json`) est prévu dans `notebooks/04_modelisation_4_modeles.ipynb`, mais non inclus dans cet entraînement faute de cache généré hors ligne.

### 1.3 Variable cible et critères d'évaluation
- **Cible** : `prix_m2 = prix_total / superficie_m2` (MAD/m²), modélisée sous forme **`log1p(prix_m2)`** en raison de sa forte asymétrie à droite (`skewness = 3,30 → −0,40`).
- **Métriques** : `RMSE_log` (critère de sélection), `MAE_log`, `R²`, ainsi que deux métriques métier en échelle réelle : **`MAE_MAD_m2`** et **`MedAPE_%`** (erreur relative médiane).

---

## 2. Phase 2 — Compréhension des données (*Data Understanding*, Lab 3)

Réalisée dans **`notebooks/02_eda.ipynb`** selon le plan en 7 parties du Lab 3 (description, statistiques, espace & temps, qualité avec `missingno`, exploration & effet de groupe, 4 figures explicatives 300 dpi, fonction `valider(df)` et décision Go/No-Go).

### 2.1 Constats initiaux (`terrains_maroc_complet.csv`, 11 259 × 15)
- **Répartition par source** : Avito `6 687` · Mubawab `4 572` (après fusion/déduplication de collecte).
- **Couverture temporelle** : collecte réalisée sur une **seule journée (`2026-12-20`)** → données en **coupe transversale** (décision **NO-GO** pour toute analyse d'évolution temporelle des prix, **GO sous conditions** pour la modélisation prédictive).
- **Qualité brute (`docs/rapport_qualite.csv`)** :
  - `1 219` annonces hors catégorie *terrain* (villas, maisons, appartements, véhicules, etc.) ;
  - `32` annonces de recherche ou location ;
  - `prix_total` manquant sur `27,6 %` (MNAR : prix « sur demande ») ;
  - `superficie_m2` manquante sur `9,0 %` (`66` valeurs invalides / suspicions `hectares ↔ m²`) ;
  - `zoning` absent à `63,3 %` (**structurel Mubawab**), mais extrêmement discriminant ;
  - `geocode_cache.json` initialement encodé en `cp1252` (problème d'accents).

### 2.2 Découvertes exploratoires clés (`docs/rapport_exploration.csv`)
- **Asymétrie forte de la cible** : sur l'aperçu filtré EDA (`5 491` terrains), médiane `2 667 MAD/m²` vs moyenne `5 111 MAD/m²` (`skew = 3,28`).
- **Relation non linéaire superficie → prix/m²** : corrélation de Pearson `−0,27` vs **Spearman `−0,63`**, justifiant `log1p` et des modèles non linéaires.
- **Effet de groupe / paradoxe de Simpson (`zoning`)** : corrélation superficie–prix quasi nulle pour `Immeuble` (`−0,08`) contre `−0,51` pour `Agricole`. Médiane par zonage : **`Agricole ≈ 112 MAD/m²`** vs **`Immeuble ≈ 7 399 MAD/m²`**.
- **Décision** : **conserver impérativement `zoning`** en créant une catégorie explicite `'Inconnu'` (et un indicateur `zoning_missing`).

![Comparaison des prix par ville](../docs/images/f1_comparaison_villes.png)
![Distribution du prix au m² par zonage](../docs/images/f2_distribution_zoning.png)
![Relation surface vs prix au m²](../docs/images/f3_relation_surface_prix.png)
![Carte de densité des prix](../docs/images/f4_carte_densite_prix.png)

---

## 3. Phase 3 — Préparation des données (*Data Preparation*, Lab 4)

Réalisée dans **`notebooks/02_data_preparation.ipynb`** en 9 parties, en respectant strictement la règle **anti-fuite** (*split train/test avant toute transformation apprise*).

### 3.1 Entonnoir de nettoyage (`docs/data_cleaning_report.csv`)
| Étape | Action | Avant | Après | Pertes | Justification |
|---|---|---:|---:|---:|---|
| SELECT | Colonnes pertinentes | 11 259 | 11 259 | 0 | 15 colonnes retenues |
| CLEAN | Filtrage `type_terrain` | 11 259 | 10 040 | −1 219 | Exclusion villas, maisons, appartements, etc. |
| CLEAN | Exclusion recherche / location | 10 040 | 10 022 | −18 | Hors vente de terrain |
| CLEAN | Drop `prix_total` manquant (MNAR) | 10 022 | 7 088 | −2 934 | Jamais d'imputation de la cible |
| CLEAN | Drop `superficie_m2` manquante | 7 088 | 6 951 | −137 | Après 50 corrections `ha → m²` et 130 récupérations regex stricte |
| CLEAN | Doublons exacts `(source, id)` | 6 951 | 6 951 | 0 | Contrôle pagination |
| CLEAN | Doublons inter-sources | 6 951 | 6 360 | −591 | Même terrain cross-posté |
| CLEAN | Seuils de domaine métier | 6 360 | **5 037** | −1 323 | `prix_total ∈ [20k, 100M]`, `surface ∈ [50, 100k m²]`, `prix_m2 ∈ [20, 80k MAD/m²]` |

### 3.2 Enrichissements spatiaux, NLP et qualité finale
- **Géocodage** : `data/raw/geocode_cache.json` ré-encodé en **UTF-8** (`878` entrées). `mapping_villes.json` enrichi à **95 modalités** (`94` villes nommées + `'autre'` ramené à **`11,9 %`**).
- **Coordonnées & distances** : `4 335` terrains géocodés (**`86,1 %`**), dont `3 592` précis (`geo_fallback = 0`, **`71,3 %`**). Lorsqu'un terrain est en `geo_fallback = 1`, `distance_centre_km` et `pente_pct` sont laissés à **`NaN`** et `vocation = 'inconnu'` (aucune distance fictive inventée).
- **Topographie** : `pente_pct` intégrée depuis `data/raw/pente_cache.json` (Open-Meteo / SRTM) pour **`3 025` terrains (`60,1 %`)**.
- **Variables métier & NLP corrigées** (`\b` sans faux positifs d'accents) :
  - `titre_foncier` : `1 646` (`32,7 %`) · `melkia` : `76` (`1,5 %`) · `statut_juridique` : `Non precise` (`3 332`), `Titre foncier` (`1 646`), `Melkia / Autre` (`59`).
  - `kw_route` : `1 772` (`35,2 %`) · `kw_lot` : `1 199` (`23,8 %`) · `kw_vue` : `680` (`13,5 %`) · `kw_viabilise` : `622` (`12,3 %`).
- **Répartition spatiale (`vocation`)** : `urbain` (`2 096`), `inconnu` (`1 445`), `periurbain` (`901`), `rural` (`595`).
- **Répartition `zoning`** : `Inconnu` (`3 263`), `Villa` (`541`), `Agricole` (`515`), `Maison` (`336`), `Immeuble` (`289`), `Industriel` (`63`), `Service public` (`30`).
- **Statistiques finales du dataset (`5 037 × 34`)** :
  - `source` : Mubawab `2 755` · Avito `2 282` ;
  - `prix_m2` : médiane **`2 461,5 MAD/m²`**, moyenne **`4 994,0 MAD/m²`**, asymétrie **`3,30`** (`log_prix_m2` : **`−0,40`**) ;
  - `superficie_m2` : médiane **`808 m²`**, moyenne **`7 400 m²`**.

### 3.3 Démonstration anti-fuite & sélection de variables (Lab 4)
Le jeu sauvegardé (`data/processed/terrains_analysis_ready.csv`/`.parquet`) reste volontairement **non encodé et non imputé**. Une séparation stratifiée par déciles de `log_prix_m2` précède l'évaluation `OneHotEncoder`/`OrdinalEncoder`, `IterativeImputer` vs `KNNImputer`, `StandardScaler`, `SelectKBest` et `RFECV` (`docs/images/prep_rfecv.png`).

![Courbe RFECV](../docs/images/prep_rfecv.png)

---

## 4. Phase 4 & 5 — Modélisation et Évaluation (Chapitre 5)

Réalisées dans **`notebooks/04_modelisation_4_modeles.ipynb`**.  
Protocole : séparation **stratifiée 80/20** (`4 029` apprentissage / `1 008` test), pipeline `ColumnTransformer` commun (imputation médiane + `log1p` sur variables asymétriques + standardisation + `OneHotEncoder(min_frequency=20)`), validation croisée **`KFold(n_splits=5, shuffle=True, random_state=1)`**.

### 4.1 Comparaison des 4 modèles (+ baseline)
Source : `docs/comparaison_modeles.csv`.

| Modèle | RMSE CV (log) | Écart-type | RMSE train | Écart train–CV | R² CV | MAE (MAD/m²) | MedAPE (%) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Forêt aléatoire (`RandomForest`)** | **1,065** | **0,036** | 0,735 | 0,330 | **0,690** | **2 582** | **45,5 %** |
| Gradient boosting (`HistGB`) | 1,075 | 0,037 | 0,863 | 0,212 | 0,685 | 2 661 | 46,7 % |
| Ridge (`RidgeCV`) | 1,118 | 0,029 | 1,089 | **0,029** | 0,659 | 2 934 | 53,3 % |
| Arbre (`max_depth=6`) | 1,201 | 0,040 | 1,081 | 0,120 | 0,607 | 2 899 | 54,2 % |
| Baseline (`DummyRegressor` médiane) | 1,993 | 0,049 | 1,993 | 0,001 | −0,082 | 4 372 | 83,8 % |

*Remarque* : le gradient boosting (`HistGradientBoostingRegressor`) se situe à moins d'un écart-type de la forêt aléatoire (`+0,009` en RMSE CV) avec un écart train–CV plus contenu (`0,212` vs `0,330`). La forêt aléatoire est retenue comme modèle final selon le meilleur score CV moyen.

![Comparaison des 4 modèles](../docs/images/comparaison_modeles.png)

### 4.2 Évaluation finale sur le jeu de test (ouvert une seule fois)
| Métrique | Valeur |
|---|---:|
| **`R²` (sur `log1p(prix_m2)`)** | **0,685** |
| **`RMSE_log`** | **1,076** |
| **`MAE_log`** | **0,739** |
| **`MAE_MAD_m2`** | **2 846 MAD/m²** |
| **`MedAPE_%`** | **45,5 %** |

Intervalle prédictif indicatif à 80 % (quantiles des résidus en validation croisée) : **`q10 = −1,154`**, **`q90 = +1,159`** (en log).

![Prédictions vs réels sur le jeu de test](../docs/images/evaluation_test.png)

### 4.3 Interprétabilité (Permutation Importance & SHAP)
Les deux méthodes convergent sur les principaux facteurs de prix :
1. **`superficie_m2`** (#1) : forte décroissance du prix au m² avec la taille du terrain (effet d'échelle et distinction grands terrains agricoles vs petits lots urbains).
2. **`zoning` (`cat__zoning_Agricole`, #2)** : un zonage agricole réduit fortement `log1p(prix_m2)` (impact SHAP de `−1,0` à `−1,2`), confirmant la pertinence d'avoir conservé `zoning` à l'étape 2.
3. **Localisation** : `latitude`, `ville_ref_casablanca`, `ville_clean_casablanca`, `longitude` capturent le gradient Nord–Sud/littoral et la prime casablancaise.
4. **Effet de confusion intéressant sur `kw_viabilise`** : un impact SHAP légèrement négatif apparaît car les grands lotissements périurbains moins chers mentionnent beaucoup plus explicitement le mot « viabilisé » que les terrains urbains denses déjà équipés.

![Importance par permutation](../docs/images/importance_variables.png)
![Valeurs SHAP](../docs/images/shap_summary.png)

---

## 5. Couverture Sentinel-2 (Maroc entier)

Le notebook **`notebooks/05_sentinel2_tache_urbaine.ipynb`** implémente l'analyse diachronique de l'extension urbaine (**été 2019 vs été 2026**) sur **Sentinel-2 L2A** via le catalogue public **Earth Search** (Element84) :
- **`MODE = "poles"` (par défaut)** : **12 pôles urbains et périurbains** couvrant l'ensemble du territoire marocain à ~20 m (Tanger, Tétouan, Oujda, Fès, Meknès, Rabat-Salé-Témara, Grand Casablanca, El Jadida, Béni Mellal, Marrakech, Agadir, Laâyoune).
- **`MODE = "national_grid"`** : découpage en tuiles sur tout le Maroc à résolution agrégée (~200 m), alternative réaliste face à la volumétrie prohibitive d'un maillage national natif à 20 m.
- **Méthode** : vote majoritaire multi-scènes peu nuageuses (`eo:cloud_cover < 10 %`) avec **`NDBI > 0`, `NDVI < 0,20`, `MNDWI < 0`**.
- **État d'exécution** : l'environnement sandbox ne disposant pas d'accès réseau vers `earth-search.aws.element84.com`, aucune image satellite n'a été simulée. Le notebook doit être exécuté en local ou sur Google Colab pour générer `app/tache_urbaine/*.png` et `app/tache_urbaine_index.json`, automatiquement affichés par l'application Streamlit.

![Couverture Sentinel-2 : 12 pôles du Maroc](../docs/images/sentinel2_couverture_maroc.png)

---

## 6. Phase 6 — Déploiement (`app/app.py`)

Une application web **Streamlit + Folium** a été développée et testée (`AppTest` : **0 exception, 0 erreur** ; endpoint santé `/_stcore/health` OK).
- **Onglet 1 — Estimateur de prix** : sélection ville/quartier (auto-remplissage `latitude`, `longitude`, `distance_centre_km`, `pente_pct` depuis `app/lieux.csv`), superficie, zonage, vocation, statut juridique, attributs NLP et vendeur → prix au m², prix total, **fourchette indicative 80 %**, mini-carte et **5 annonces comparables**. *(Exemple vérifié : `Casablanca / 2 Mars, 300 m², Villa, Titre foncier → 7 445 MAD/m²`.)*
- **Onglet 2 — Carte interactive** : filtres multi-critères (ville, vocation, zonage, géocodage précis, plage de prix), KPI dynamiques, marqueurs colorés par tranche de prix et **superposition automatique des couches Sentinel-2** dès qu'elles sont présentes dans `app/tache_urbaine/`.
- **Onglet 3 — Modèle & SHAP** : tableau CV, figures de comparaison, test réel vs prédit, permutation importance, SHAP et fiche modèle (`models/fiche_modele.md`).
- **Onglet 4 — Méthodologie & Limites** : entonnoir de nettoyage, carte des 12 pôles Sentinel-2 et limites assumées.

Lancement :
```bash
pip install -r app/requirements.txt
streamlit run app/app.py
```

---

## 7. Limites méthodologiques & perspectives

### Limites connues
1. **Prix affichés ≠ prix de transaction** : les annonces en ligne intègrent des marges de négociation et ne couvrent pas le marché informel.
2. **Coupe transversale unique (`2026-12-20`)** : aucune dynamique temporelle des prix ne peut être inférée.
3. **Géocodage approché** : `28,7 %` des terrains sont sans coordonnées de quartier précises (`geo_fallback = 1`, distances laissées à `NaN`).
4. **Erreur résiduelle importante (`MedAPE = 45,5 %`)** : reflet d'une forte hétérogénéité locale non observée (façade, coefficient d'occupation des sols / `R+n`, largeur de voie, litiges, etc.).
5. **Sentinel-2** : risque de confusion **sol nu / roche vs bâti** en climat semi-aride/aride avec le seul trio d'indices `NDBI / NDVI / MNDWI`.
6. **Variable `distance_route_km`** : prête dans le code mais absente sans génération locale du cache Overpass `data/raw/routes_osm.json`.

### Perspectives d'amélioration
- Exécuter `notebooks/05_sentinel2_tache_urbaine.ipynb` sur Google Colab et croiser avec **Dynamic World / GHSL** pour réduire la confusion sol nu / bâti.
- Générer le cache Overpass (`routes_osm.json`) et ré-entraîner le modèle avec `distance_route_km` et des POIs urbains (écoles, tramway, gares, littoral).
- Réaliser des **collectes mensuelles** afin de suivre l'inflation foncière et disposer d'une validation temporelle.
- Compléter la modélisation par un modèle quantile ou **conformal prediction** pour des intervalles de confiance calibrés par segment (`urbain` vs `rural`).

---

## 8. Organisation finale du dépôt

- **`notebooks/`** : pipeline complet numéroté (`01_scraping`, `02_eda`, `02_data_preparation`, `04_modelisation_4_modeles`, `05_sentinel2_tache_urbaine`).
- **`src/`** : scripts Python de scraping et de fusion.
- **`data/raw/`** & **`data/processed/`** : données actives (caches UTF-8 `geocode_cache.json` et `pente_cache.json`, dataset final `5 037 × 34`).
- **`docs/`** & **`docs/images/`** : rapports CSV reproductibles et figures finales actives.
- **`models/`** : fiche modèle (`fiche_modele.md`).
- **`app/`** : application Streamlit + Folium prête au déploiement.
- **`rapport/`** : présent rapport final (`rapport_final.md`).
- **`archive/`** : anciens tests, versions V1, images orphelines et brouillons **conservés sans suppression** (voir `archive/README.md`).
