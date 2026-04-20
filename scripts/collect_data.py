import requests
import subprocess
import os
import shutil
from datetime import datetime, timedelta

ORG = "expressjs"
LIMIT_DATE = datetime.now() - timedelta(days=30)

def get_active_repos():
    # Nota: Si te da error de "Rate Limit", podrías necesitar un Token de GitHub
    url = f"https://api.github.com/orgs/{ORG}/repos?per_page=100"
    response = requests.get(url).json()
    active_repos = []
    
    for repo in response:
        if repo['pushed_at']:
            pushed_at = datetime.strptime(repo['pushed_at'], "%Y-%m-%dT%H:%M:%SZ")
            if pushed_at > LIMIT_DATE:
                active_repos.append((repo['name'], repo['clone_url']))
    return active_repos

def process_repos(repos):
    if not os.path.exists('data'): os.makedirs('data')
    
    for name, url in repos:
        temp_path = f"temp_{name}"
        print(f"\n🚀 Procesando: {name}...")
        
        # 1. Clonar (solo el último commit para ir más rápido)
        subprocess.run(["git", "clone", "--depth", "1", url, temp_path], shell=True)
        
        # 2. Generar SBOM con Syft
        print(f"📦 Generando SBOM...")
        subprocess.run(["syft", temp_path, "-o", "json", "--file", f"data/{name}_sbom.json"], shell=True)
        
        # 3. Analizar Vulnerabilidades con Grype
        print(f"🛡️ Buscando vulnerabilidades...")
        subprocess.run(["grype", f"sbom:data/{name}_sbom.json", "-o", "json", "--file", f"data/{name}_vulns.json"], shell=True)
        
        # 4. Limpieza: Borrar la carpeta clonada para no llenar el disco
        shutil.rmtree(temp_path, ignore_errors=True)
        print(f"✅ Finalizado: {name}")

if __name__ == "__main__":
    repos = get_active_repos()
    print(f"🔍 Se encontraron {len(repos)} repositorios activos en '{ORG}' durante el último mes.")
    process_repos(repos)
    print("\n✨ ¡Listo! Revisa la carpeta /data para ver los resultados.")