"""
COMBINER AVITO + MUBAWAB - Version corrigée WSL
"""
import pandas as pd
import os

print("="*60)
print("🔗 COMBINAISON AVITO + MUBAWAB")
print("="*60)

# Charger les deux sources
print("\n📂 Chargement des données...")

# Chemins relatifs (on est déjà dans le projet)
df_avito = pd.read_csv('data/raw/avito_terrains_complet_final.csv')
print(f"✅ Avito chargé : {len(df_avito)} annonces")

df_mubawab = pd.read_csv('data/raw/mubawab_terrains_final.csv')
print(f"✅ Mubawab chargé : {len(df_mubawab)} annonces")

# Combiner
print("\n🔗 Combinaison...")
df_complet = pd.concat([df_avito, df_mubawab], ignore_index=True)
print(f"✅ Total avant dédoublonnage : {len(df_complet)} annonces")

# Supprimer les doublons
print("\n🧹 Suppression des doublons...")
df_avant = len(df_complet)
df_complet = df_complet.drop_duplicates(
    subset=['titre', 'prix_total', 'superficie_m2'], 
    keep='first'
)
print(f"✅ Doublons supprimés : {df_avant - len(df_complet)}")
print(f"✅ Total final : {len(df_complet)} annonces")

# Statistiques
print(f"\n{'='*60}")
print("📊 STATISTIQUES DU DATASET COMBINÉ")
print(f"{'='*60}")
print(f"Total annonces        : {len(df_complet)}")
print(f"Avec prix             : {df_complet['prix_total'].notna().sum()} ({df_complet['prix_total'].notna().sum()/len(df_complet)*100:.1f}%)")
print(f"Avec surface          : {df_complet['superficie_m2'].notna().sum()} ({df_complet['superficie_m2'].notna().sum()/len(df_complet)*100:.1f}%)")
print(f"Prix + Surface        : {df_complet[['prix_total','superficie_m2']].dropna().shape[0]} ({df_complet[['prix_total','superficie_m2']].dropna().shape[0]/len(df_complet)*100:.1f}%)")
print(f"Avec titre foncier    : {df_complet['titre_foncier'].sum()} ({df_complet['titre_foncier'].sum()/len(df_complet)*100:.1f}%)")

print(f"\n📍 Répartition par source :")
print(df_complet['source'].value_counts().to_string())

print(f"\n📍 Top 15 villes :")
print(df_complet['ville'].value_counts().head(15).to_string())

# Prix moyen par ville (top 10)
df_avec_prix = df_complet[df_complet['prix_total'].notna()]
if len(df_avec_prix) > 0:
    print(f"\n💰 Prix moyen par ville (top 10, min 10 annonces) :")
    prix_par_ville = df_avec_prix.groupby('ville')['prix_total'].agg(['mean', 'count'])
    prix_par_ville = prix_par_ville[prix_par_ville['count'] >= 10].sort_values('mean', ascending=False).head(10)
    prix_par_ville['mean'] = prix_par_ville['mean'].apply(lambda x: f"{x:,.0f} MAD")
    print(prix_par_ville.to_string())

# Sauvegarder
print(f"\n💾 Sauvegarde...")
os.makedirs('data/processed', exist_ok=True)
output_file = 'data/processed/terrains_maroc_complet.csv'
df_complet.to_csv(output_file, index=False, encoding='utf-8-sig')

print(f"\n{'='*60}")
print(f"✅ DATASET FINAL SAUVEGARDÉ")
print(f"{'='*60}")
print(f"📁 Fichier : {output_file}")
print(f"📊 Lignes : {len(df_complet)}")
print(f"📋 Colonnes : {len(df_complet.columns)}")
print(f"\n✅ Colonnes disponibles :")
for col in df_complet.columns:
    print(f"  - {col}")

print(f"\n{'='*60}")
print("🎯 PROCHAINES ÉTAPES")
print(f"{'='*60}")
print("1. ✅ Scraping Avito + Mubawab : TERMINÉ")
print("2. 🔄 Géocodage (Nominatim) : À FAIRE")
print("3. 🔄 Nettoyage + Feature Engineering : À FAIRE")
print("4. 🔄 Analyse exploratoire (EDA) : À FAIRE")
print("5. 🔄 Modélisation (ML) : À FAIRE")
print(f"{'='*60}\n")