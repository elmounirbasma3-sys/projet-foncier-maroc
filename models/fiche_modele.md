# Fiche modèle : prix au m² des terrains (Maroc)
- **Modèle retenu** : forêt aléatoire (parmi Ridge, Arbre de décision, Forêt aléatoire, HistGradientBoosting)
- **Données** : annonces Avito et Mubawab filtrées (`terrains_analysis_ready.csv`, 4029 en apprentissage, 1008 en test)
- **Cible** : `log1p(prix_m2)` (MAD/m²)
- **Variables intégrées** : superficie, localisation, distance au centre, pente (`pente_pct`), `vocation`, `zoning`, `titre_foncier`, `melkia`, `statut_juridique`, signaux NLP corrigés (`kw_route`, `kw_viabilise`, `kw_vue`, `kw_lot`), `type_vendeur`, `source`
- **Scores sur le jeu de test** : RMSE_log = 1.076, MAE_log = 0.739, R2 = 0.685, MAE_MAD_m2 = 2845.773, MedAPE_% = 45.450
- **Intervalle indicatif (80 %)** : quantiles CV `q10 = -1.154`, `q90 = 1.159` (en log)
- **Usage prévu** : estimation indicative d'aide à la décision
- **Limites** : prix affichés (non transactionnels), collecte en coupe transversale (2026-12-20), géocodage approché pour une partie des annonces, `distance_route_km` absent sans cache Overpass local
- **Environnement** : scikit-learn 1.9.1
