"""
SCRAPER AVITO COMPLET - Sujet 10 : Prix du Foncier Maroc
Extraction depuis __NEXT_DATA__ (structure Next.js)
"""
import requests
from bs4 import BeautifulSoup
import json
import pandas as pd
import time
import re
from datetime import datetime
import os

class AvitoScraperMaroc:
    def __init__(self):
        self.headers = {
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8",
        }
        self.base_url = "https://www.avito.ma/fr"
        self.annonces_collectees = []
        
    def extraire_donnees_annonce(self, annonce_json):
        """Extrait toutes les données d'une annonce depuis le JSON"""
        try:
            # ID et URL
            ad_id = annonce_json.get('listId', '')
            url = annonce_json.get('href', '')
            
            # Titre et description
            titre = annonce_json.get('subject', '')
            description = annonce_json.get('description', '')
            
            # Prix
            prix_data = annonce_json.get('price', {})
            if isinstance(prix_data, dict):
                prix = prix_data.get('value') or prix_data.get('amount') or prix_data.get('price')
            else:
                prix = prix_data
            
            # Surface (depuis params.secondary)
            surface = None
            params = annonce_json.get('params', {})
            if isinstance(params, dict):
                secondary = params.get('secondary', [])
                for param in secondary:
                    if param.get('key') == 'size':
                        surface = param.get('value')
                        break
            
            # Localisation
            location = annonce_json.get('location', '')
            # Séparer ville et quartier
            if ',' in location:
                ville, quartier = location.split(',', 1)
                ville = ville.strip()
                quartier = quartier.strip()
            else:
                ville = location
                quartier = ''
            
            # Vendeur
            seller = annonce_json.get('seller', {})
            type_vendeur = seller.get('type', '')  # PRIVATE ou PRO
            
            # Catégorie
            category = annonce_json.get('category', {})
            type_terrain = category.get('name', '')
            
            # Zoning (agricole, urbain, etc.)
            zoning = None
            for param in params.get('secondary', []):
                if param.get('key') == 'zoning':
                    zoning = param.get('value')
                    break
            
            # Date
            date_annonce = annonce_json.get('date', '')
            
            # Détection titre foncier (NLP simple)
            titre_lower = titre.lower()
            desc_lower = description.lower()
            titre_foncier = any(mot in titre_lower or mot in desc_lower 
                               for mot in ['titré', 'titre foncier', 'melkia', 'mulkia', 'titree'])
            
            return {
                'source': 'avito',
                'id_annonce': ad_id,
                'url': url,
                'titre': titre,
                'description': description,
                'prix_total': prix,
                'superficie_m2': surface,
                'ville': ville,
                'quartier': quartier,
                'type_terrain': type_terrain,
                'zoning': zoning,
                'titre_foncier': titre_foncier,
                'type_vendeur': type_vendeur,
                'date_annonce': date_annonce,
                'date_scraping': datetime.now().isoformat()
            }
        except Exception as e:
            print(f"⚠️ Erreur extraction annonce: {e}")
            return None
    
    def scraper_page(self, url):
        """Scrape une page de résultats"""
        try:
            response = requests.get(url, headers=self.headers, timeout=15)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'lxml')
            script_next = soup.find('script', id='__NEXT_DATA__')
            
            if not script_next:
                print(f"❌ Pas de __NEXT_DATA__ sur {url}")
                return []
            
            data = json.loads(script_next.string)
            annonces = data['props']['pageProps']['componentProps']['ads']['ads']
            
            resultats = []
            for annonce in annonces:
                donnees = self.extraire_donnees_annonce(annonce)
                if donnees:
                    resultats.append(donnees)
            
            return resultats
            
        except Exception as e:
            print(f"❌ Erreur scraping {url}: {e}")
            return []
    
    def scraper_categorie(self, categorie="terrains_et_fermes", ville=None, max_pages=10):
        """
        Scrape une catégorie complète
        categorie: 'terrains_et_fermes', 'terrains_a_vendre', etc.
        ville: 'casablanca', 'rabat', etc. ou None pour tout le Maroc
        """
        print(f"\n{'='*60}")
        print(f"🚀 Démarrage scraping : {categorie}")
        if ville:
            print(f"📍 Ville : {ville}")
        else:
            print(f"📍 Zone : Tout le Maroc")
        print(f"{'='*60}\n")
        
        toutes_annonces = []
        
        for page in range(1, max_pages + 1):
            # Construction de l'URL
            if ville:
                url = f"{self.base_url}/{ville}/{categorie}?o={page}"
            else:
                url = f"{self.base_url}/maroc/{categorie}?o={page}"
            
            print(f"📄 Page {page}/{max_pages} : {url}")
            
            annonces_page = self.scraper_page(url)
            
            if not annonces_page:
                print(f"⚠️ Aucune annonce sur la page {page}, arrêt.")
                break
            
            toutes_annonces.extend(annonces_page)
            print(f"✅ {len(annonces_page)} annonces extraites (Total: {len(toutes_annonces)})")
            
            # Pause pour respecter le serveur
            time.sleep(2)
        
        self.annonces_collectees.extend(toutes_annonces)
        return toutes_annonces
    
    def sauvegarder(self, filename="avito_terrains.csv"):
        """Sauvegarde les annonces en CSV"""
        if not self.annonces_collectees:
            print("❌ Aucune annonce à sauvegarder")
            return
        
        df = pd.DataFrame(self.annonces_collectees)
        
        # Créer le dossier si nécessaire
        os.makedirs('data/raw', exist_ok=True)
        filepath = f'data/raw/{filename}'
        
        df.to_csv(filepath, index=False, encoding='utf-8-sig')
        print(f"\n✅ {len(df)} annonces sauvegardées dans {filepath}")
        print(f"📊 Colonnes : {list(df.columns)}")
        
        return df

# ============================================================
# UTILISATION
# ============================================================

if __name__ == "__main__":
    scraper = AvitoScraperMaroc()
    
    # OPTION 1 : Tout le Maroc
    scraper.scraper_categorie(
        categorie="terrains_et_fermes",
        ville=None,  # Tout le Maroc
        max_pages=50  # 50 pages × 46 annonces ≈ 2300 annonces
    )
    
    # OPTION 2 : Par ville (pour compléter)
    # villes = ['casablanca', 'rabat', 'marrakech', 'tanger', 'agadir', 'fes']
    # for ville in villes:
    #     scraper.scraper_categorie(
    #         categorie="terrains_et_fermes",
    #         ville=ville,
    #         max_pages=20
    #     )
    
    # Sauvegarder
    df = scraper.sauvegarder("avito_terrains_maroc_complet.csv")
    
    # Statistiques rapides
    print(f"\n{'='*60}")
    print("📊 STATISTIQUES")
    print(f"{'='*60}")
    print(f"Total annonces : {len(df)}")
    print(f"Avec prix : {df['prix_total'].notna().sum()}")
    print(f"Avec surface : {df['superficie_m2'].notna().sum()}")
    print(f"Avec titre foncier : {df['titre_foncier'].sum()}")
    print(f"\nTop 5 villes :")
    print(df['ville'].value_counts().head())