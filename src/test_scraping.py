"""
Test 1 : scraper UNE page de résultats Avito (terrains, tout le Maroc)
Objectif : vérifier qu'on accède au site et comprendre sa structure
"""
import requests
import re
import json
from bs4 import BeautifulSoup

URL = "https://www.avito.ma/fr/maroc/terrains-%C3%A0_vendre"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0 Safari/537.36",
    "Accept-Language": "fr-FR,fr;q=0.9",
}

print("1. Envoi de la requête...")
resp = requests.get(URL, headers=HEADERS, timeout=20)
print(f"   Code HTTP : {resp.status_code}")   # 200 = OK, 403 = bloqué

html = resp.text
print(f"   Taille HTML : {len(html)} caractères")

# ---- TEST A : y a-t-il des coordonnées GPS dans la page ? ----
latitudes = re.findall(r'"latitude"\s*:\s*(-?\d+\.?\d*)', html)
longitudes = re.findall(r'"longitude"\s*:\s*(-?\d+\.?\d*)', html)
print(f"\n2. Coordonnées GPS trouvées dans le HTML : {len(latitudes)}")

# ---- TEST B : y a-t-il un bloc JSON embarqué ? ----
soup = BeautifulSoup(html, "lxml")
script_next = soup.find("script", id="__NEXT_DATA__")
if script_next:
    print("3. ✅ Bloc __NEXT_DATA__ trouvé (site en Next.js)")
    data = json.loads(script_next.string)
    # On sauvegarde pour l'inspecter
    with open("data/raw/debug_next_data.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print("   → sauvegardé dans data/raw/debug_next_data.json (ouvre-le !)")
else:
    print("3. Pas de __NEXT_DATA__ → on parsera le HTML classique")

# ---- Sauvegarde du HTML brut pour inspection ----
with open("data/raw/debug_page1.html", "w", encoding="utf-8") as f:
    f.write(html)
print("\nHTML sauvegardé dans data/raw/debug_page1.html")
print("→ Ouvre ce fichier et cherche : prix, titre, lien d'une annonce")