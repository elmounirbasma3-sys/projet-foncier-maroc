# Note de cadrage - Prix du foncier en périphérie urbaine

**Équipe :** EL MOUNIR Basma + ABERGHAZ Fatima Zahra 

**Zone d'étude :** Grand Casablanca (Bouskoura, Nouaceur, Berrechid...)

**Période :** Nov-Déc 2026

### 1. Contexte métier
La pression foncière en périphérie de Casablanca rend les prix très volatils
et opaques. Investisseurs et particuliers n'ont pas d'outil fiable d'estimation.

### 2. Problématique
Comment prédire le prix au m² d'un terrain à partir de ses caractéristiques
et de sa localisation ?

### 3. Objectifs
- Métier : estimer le juste prix d'un terrain
- Data Science : modèle de régression prix_m2 avec R² > 0.70
- SIG : carte des prix + expansion urbaine Sentinel-2

### 4. Sources hétérogènes (5 sources = validé pour le prof)
1. Avito.ma (scraping) - prix, superficie, lieu, description
2. Mubawab.ma (scraping) - prix, superficie, lieu
3. OpenStreetMap / Nominatim (API) - géocodage + distance routes
4. SRTM 30m (DEM) - altitude, pente
5. Sentinel-2 (2020 vs 2024) - tache urbaine

### 5. Variables cibles
Target : prix_m2 (MAD/m²) = prix_total / superficie_m2
Features : superficie_m2, distance_centre_km, distance_route_km, vocation,
titre_foncier (0/1), lat, lon, pente, commune

### 6. Livrables
- Dataset CSV + GeoJSON nettoyé
- 3 modèles comparés (RF, XGBoost, LightGBM) + CV + SHAP
- App Streamlit avec carte Folium + prédiction
- Rapport CRISP-DM

### 7. Risques
- Anti-scraping Avito -> solution : Selenium + pauses + cache
- Annonces sans superficie -> solution : regex sur titre/description
- Géocodage imprécis -> solution : centroïdes communes manuel