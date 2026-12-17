"""
SCRAPER MUBAWAB COMPLET - Version Anti-Détection
"""
import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import re
from datetime import datetime
import os
import warnings
import random

warnings.filterwarnings("ignore")
from bs4 import XMLParsedAsHTMLWarning
warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)

class MubawabScraperComplet:
    def __init__(self):
        # Rotation de User-Agents
        self.user_agents = [
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        ]
        self.base_url = "https://www.mubawab.ma"
        self.annonces = []
        self.ids_vus = set()
        self.session = requests.Session()  # Garder les cookies
        
    def get_headers(self):
        """Headers aléatoires pour chaque requête"""
        return {
            "User-Agent": random.choice(self.user_agents),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate, br",
            "DNT": "1",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
            "Cache-Control": "max-age=0",
        }
        
    def extraire_nombre(self, texte):
        if not texte:
            return None
        nombres = re.sub(r'[^\d]', '', str(texte))
        return int(nombres) if nombres else None
    
    def extraire_surface(self, texte):
        if not texte:
            return None
        match = re.search(r'(\d+)', str(texte).replace(' ', ''))
        return int(match.group(1)) if match else None
    
    def scraper_page(self, url):
        try:
            # Délai aléatoire entre 2 et 5 secondes
            time.sleep(random.uniform(2, 5))
            
            response = self.session.get(url, headers=self.get_headers(), timeout=20)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'lxml')
            
            annonces_html = soup.find_all('div', class_='listingBox')
            
            if not annonces_html:
                # Debug : sauvegarder la page qui ne marche pas
                with open(f'data/raw/debug_mubawab_page.html', 'w', encoding='utf-8') as f:
                    f.write(response.text)
                return []
            
            resultats = []
            for annonce in annonces_html:
                try:
                    url_annonce = annonce.get('linkref', '')
                    input_id = annonce.find('input', class_='adId')
                    ad_id = input_id.get('value', '') if input_id else ''
                    
                    if ad_id in self.ids_vus:
                        continue
                    self.ids_vus.add(ad_id)
                    
                    img = annonce.find('img', class_='sliderImage')
                    titre = img.get('alt', '') if img else ''
                    if not titre:
                        h2 = annonce.find('h2', class_='listingTit')
                        titre = h2.get_text(strip=True) if h2 else ''
                    
                    prix_span = annonce.find('span', class_='priceTag')
                    prix = self.extraire_nombre(prix_span.get_text()) if prix_span else None
                    
                    surface = None
                    surface_div = annonce.find('div', class_='adDetailFeature')
                    if surface_div:
                        surface = self.extraire_surface(surface_div.get_text())
                    if not surface and titre:
                        surface = self.extraire_surface(titre)
                    
                    lieu_span = annonce.find('span', class_='listingH3')
                    lieu = lieu_span.get_text(strip=True) if lieu_span else ''
                    lieu = lieu.replace('\xa0', ' ').strip()
                    
                    if ',' in lieu:
                        parties = lieu.split(',')
                        ville = parties[-1].strip()
                        quartier = parties[0].strip() if len(parties) > 1 else ''
                    else:
                        ville = lieu
                        quartier = ''
                    
                    desc_p = annonce.find('p', class_='descLi')
                    description = desc_p.get_text(strip=True) if desc_p else ''
                    
                    titre_lower = titre.lower()
                    desc_lower = description.lower()
                    titre_foncier = any(mot in titre_lower or mot in desc_lower 
                                       for mot in ['titré', 'titre foncier', 'melkia', 'titree'])
                    
                    resultats.append({
                        'source': 'mubawab',
                        'id_annonce': ad_id,
                        'url': url_annonce,
                        'titre': titre,
                        'description': description,
                        'prix_total': prix,
                        'superficie_m2': surface,
                        'ville': ville,
                        'quartier': quartier,
                        'type_terrain': 'Terrain',
                        'zoning': None,
                        'titre_foncier': titre_foncier,
                        'type_vendeur': '',
                        'date_annonce': '',
                        'date_scraping': datetime.now().isoformat()
                    })
                    
                except Exception as e:
                    continue
            
            return resultats
            
        except Exception as e:
            print(f"\n❌ Erreur page: {e}")
            return []
    
    def scraper_terrains(self, max_pages=150):
        print("="*60)
        print("🚀 MUBAWAB SCRAPING COMPLET (Anti-Détection)")
        print("="*60)
        print(f"⏱️  Objectif : {max_pages} pages (~{max_pages*32} annonces)")
        print(f"⏱️  Temps estimé : {max_pages*4} secondes (~{max_pages*4//60} min)\n")
        
        pages_vides_consecutives = 0
        
        for page in range(1, max_pages + 1):
            url = f"{self.base_url}/fr/cc/terrains-a-vendre:p:{page}"
            
            print(f"📄 Page {page:3}/{max_pages} | Total: {len(self.annonces):5} | ", end='')
            
            annonces_page = self.scraper_page(url)
            
            if not annonces_page:
                pages_vides_consecutives += 1
                print(f"❌ Vide ({pages_vides_consecutives}/5)")
                if pages_vides_consecutives >= 5:
                    print(f"\n⚠️  5 pages vides consécutives, arrêt.")
                    break
            else:
                pages_vides_consecutives = 0
                self.annonces.extend(annonces_page)
                print(f"✅ {len(annonces_page)} nouvelles")
            
            # Sauvegarde intermédiaire tous les 10 pages
            if page % 10 == 0:
                self.sauvegarder("mubawab_terrains_intermediaire.csv")
                print(f"💾 Sauvegarde intermédiaire ({len(self.annonces)} annonces)")
        
        print(f"\n{'='*60}")
        print(f"✅ SCRAPING TERMINÉ : {len(self.annonces)} annonces")
        print(f"{'='*60}")
        
        return self.annonces
    
    def sauvegarder(self, filename="mubawab_terrains_complet.csv"):
        if not self.annonces:
            print("❌ Aucune annonce")
            return None
        
        df = pd.DataFrame(self.annonces)
        os.makedirs('data/raw', exist_ok=True)
        filepath = f'data/raw/{filename}'
        df.to_csv(filepath, index=False, encoding='utf-8-sig')
        
        return df
    
    def afficher_stats(self):
        if not self.annonces:
            return
        
        df = pd.DataFrame(self.annonces)
        
        print(f"\n{'='*60}")
        print("📊 STATISTIQUES MUBAWAB")
        print(f"{'='*60}")
        print(f"Total annonces        : {len(df)}")
        print(f"Avec prix             : {df['prix_total'].notna().sum()} ({df['prix_total'].notna().sum()/len(df)*100:.1f}%)")
        print(f"Avec surface          : {df['superficie_m2'].notna().sum()} ({df['superficie_m2'].notna().sum()/len(df)*100:.1f}%)")
        print(f"Prix + Surface        : {df[['prix_total','superficie_m2']].dropna().shape[0]} ({df[['prix_total','superficie_m2']].dropna().shape[0]/len(df)*100:.1f}%)")
        print(f"Avec titre foncier    : {df['titre_foncier'].sum()}")
        print(f"\n📍 Top 10 villes :")
        print(df['ville'].value_counts().head(10).to_string())
        if df['prix_total'].notna().sum() > 0:
            print(f"\n💰 Prix moyen : {df['prix_total'].mean():,.0f} MAD")
        if df['superficie_m2'].notna().sum() > 0:
            print(f"📏 Surface moyenne : {df['superficie_m2'].mean():,.0f} m²")

# ============================================================
# LANCEMENT
# ============================================================
if __name__ == "__main__":
    print("\n" + "="*60)
    print("🚀 DÉMARRAGE DU SCRAPING MUBAWAB")
    print("="*60)
    print("⏱️  Durée estimée : 10-15 minutes")
    print("☕ Prends un café, ça va tourner...\n")
    
    scraper = MubawabScraperComplet()
    scraper.scraper_terrains(max_pages=150)
    df = scraper.sauvegarder("mubawab_terrains_final.csv")
    scraper.afficher_stats()
    
    print(f"\n{'='*60}")
    print("💾 Fichier sauvegardé : data/raw/mubawab_terrains_final.csv")
    print(f"{'='*60}\n")