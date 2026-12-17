"""
SCRAPER AVITO COMPLET - Version Production
Toutes catégories + toutes pages = ~10 000 annonces
"""
import requests
from bs4 import BeautifulSoup
import json
import pandas as pd
import time
import re
from datetime import datetime
import os
from concurrent.futures import ThreadPoolExecutor, as_completed

class AvitoScraperMarocComplet:
    def __init__(self):
        self.headers = {
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8",
        }
        self.base_url = "https://www.avito.ma/fr"
        self.annonces_collectees = []
        self.ids_deja_vus = set()  # Pour éviter doublons
        
    def extraire_donnees_annonce(self, annonce_json):
        """Extrait toutes les données d'une annonce"""
        try:
            ad_id = annonce_json.get('listId', '')
            
            # Éviter les doublons
            if ad_id in self.ids_deja_vus:
                return None
            self.ids_deja_vus.add(ad_id)
            
            url = annonce_json.get('href', '')
            titre = annonce_json.get('subject', '')
            description = annonce_json.get('description', '')
            
            # Prix
            prix_data = annonce_json.get('price', {})
            if isinstance(prix_data, dict):
                prix = prix_data.get('value') or prix_data.get('amount')
            else:
                prix = prix_data
            
            # Surface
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
            if ',' in location:
                ville, quartier = location.split(',', 1)
                ville = ville.strip()
                quartier = quartier.strip()
            else:
                ville = location
                quartier = ''
            
            # Vendeur
            seller = annonce_json.get('seller', {})
            type_vendeur = seller.get('type', '')
            
            # Catégorie
            category = annonce_json.get('category', {})
            type_terrain = category.get('name', '')
            
            # Zoning
            zoning = None
            for param in params.get('secondary', []):
                if param.get('key') == 'zoning':
                    zoning = param.get('value')
                    break
            
            date_annonce = annonce_json.get('date', '')
            
            # Titre foncier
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
            return None
    
    def scraper_page(self, url):
        """Scrape une page de résultats"""
        try:
            response = requests.get(url, headers=self.headers, timeout=15)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'lxml')
            script_next = soup.find('script', id='__NEXT_DATA__')
            
            if not script_next:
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
            print(f"❌ Erreur {url}: {e}")
            return []
    
    def scraper_categorie(self, categorie, max_pages=200):
        """Scrape une catégorie complète"""
        print(f"\n{'='*60}")
        print(f"🚀 Catégorie : {categorie}")
        print(f"{'='*60}\n")
        
        toutes_annonces = []
        page = 1
        pages_vides_consecutives = 0
        
        while page <= max_pages and pages_vides_consecutives < 3:
            url = f"{self.base_url}/maroc/{categorie}?o={page}"
            
            print(f"📄 Page {page} : {len(toutes_annonces)} annonces collectées", end='\r')
            
            annonces_page = self.scraper_page(url)
            
            if not annonces_page:
                pages_vides_consecutives += 1
            else:
                pages_vides_consecutives = 0
                toutes_annonces.extend(annonces_page)
            
            page += 1
            time.sleep(1.5)  # Respect serveur
        
        print(f"\n✅ {categorie} : {len(toutes_annonces)} annonces extraites")
        return toutes_annonces
    
    def scraper_toutes_categories(self):
        """Scrape toutes les catégories de terrains"""
        categories = [
            "terrains_et_fermes",           # Terrains agricoles + fermes
            "terrains_à_vendre",            # Terrains constructibles
            "terrains_et_fermes-à_vendre",  # Variante URL
        ]
        
        for cat in categories:
            annonces = self.scraper_categorie(cat, max_pages=150)
            self.annonces_collectees.extend(annonces)
            
            # Sauvegarde intermédiaire
            if self.annonces_collectees:
                self.sauvegarder(f"avito_terrains_temp.csv")
    
    def sauvegarder(self, filename="avito_terrains.csv"):
        """Sauvegarde en CSV"""
        if not self.annonces_collectees:
            return None
        
        df = pd.DataFrame(self.annonces_collectees)
        os.makedirs('data/raw', exist_ok=True)
        filepath = f'data/raw/{filename}'
        df.to_csv(filepath, index=False, encoding='utf-8-sig')
        
        return df

# ============================================================
# LANCEMENT
# ============================================================
if __name__ == "__main__":
    scraper = AvitoScraperMarocComplet()
    
    print("🚀 DÉMARRAGE DU SCRAPING AVITO COMPLET")
    print("⏱️  Temps estimé : 30-45 minutes")
    print("☕ Prends un café, ça va tourner...\n")
    
    scraper.scraper_toutes_categories()
    
    df = scraper.sauvegarder("avito_terrains_complet_final.csv")
    
    print(f"\n{'='*60}")
    print("🎉 SCRAPING TERMINÉ")
    print(f"{'='*60}")
    print(f"📊 Total annonces : {len(df)}")
    print(f"💰 Avec prix : {df['prix_total'].notna().sum()}")
    print(f"📏 Avec surface : {df['superficie_m2'].notna().sum()}")
    print(f"✅ Prix + Surface : {df[['prix_total','superficie_m2']].dropna().shape[0]}")
    print(f"\n📍 Top 10 villes :")
    print(df['ville'].value_counts().head(10))