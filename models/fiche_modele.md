# Fiche modèle : prix au m² des terrains
- Modèle : Ridge
- Données : annonces Avito et Mubawab (4445 en apprentissage, 1112 en test)
- Cible : log1p(prix au m², MAD)
- Scores sur le test : RMSE_log = 1.103, MAE_log = 0.825, R2 = 0.674, MAE_MAD_m2 = 3756.514, MedAPE_% = 57.084
- Usage prévu : estimation indicative
- Limites : prix demandés (pas prix de vente), géocodage approximatif pour une partie des annonces
- scikit-learn 1.7.2
