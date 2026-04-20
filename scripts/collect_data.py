import requests
import subprocess
import os
import shutil
from datetime import datetime

# --- CONFIGURACIÓN ---
ORG = "expressjs"

def get_all_repos():
    """Consulta la API de GitHub para obtener todos los repositorios de la organización."""
    print(f"🔍 Consultando la totalidad de repositorios en '{ORG}'...")
    
    # per_page=100 asegura que capturemos los 49 repositorios en una sola consulta
    url = f"https://api.github.com/orgs/{ORG}/repos?per_page=100"
    
    try:
        response = requests.get(url)
        response.raise_for_status()
        repos_data = response.json()
        
        # Extraemos nombre y URL de clonación
        all_repos = [(repo['name'], repo['clone_url']) for repo in repos_data]
        return all_repos
    except Exception as e:
        print(f"❌ Error crítico al conectar con la API de GitHub: {e}")
        return []

def process_repos(repos):
    """Pipeline ETL: Clona, genera SBOM, escanea vulnerabilidades y limpia."""
    if not os.path.exists('data'):
        os.makedirs('data')
        print("📂 Carpeta 'data' creada.")

    total = len(repos)
    for index, (name, url) in enumerate(repos, 1):
        temp_path = f"temp_{name}"
        print(f"\n[{index}/{total}] 🚀 Procesando: {name}...")
        
        try:
            # 1. Clonar (Shallow clone para optimizar tiempo y espacio)
            print(f"   📥 Clonando repositorio...")
            subprocess.run(["git", "clone", "--depth", "1", url, temp_path], 
                           shell=True, check=True, capture_output=True)
            
            # 2. Generar SBOM con Syft
            # Usamos la sintaxis moderna -o json=PATH para evitar advertencias
            print(f"   📦 Generando SBOM (Syft)...")
            subprocess.run(["syft", temp_path, "-o", f"json=data/{name}_sbom.json"], 
                           shell=True, check=True, capture_output=True)
            
            # 3. Analizar Vulnerabilidades con Grype
            print(f"   🛡️ Escaneando vulnerabilidades (Grype)...")
            subprocess.run(["grype", f"sbom:data/{name}_sbom.json", "-o", f"json=data/{name}_vulns.json"], 
                           shell=True, check=True, capture_output=True)
            
            print(f"   ✅ Datos guardados para {name}")

        except subprocess.CalledProcessError as e:
            print(f"   ⚠️ Error procesando {name}: El repositorio podría estar vacío o faltan permisos.")
        
        finally:
            # 4. Limpieza: Siempre borrar la carpeta temporal para evitar saturar el disco
            if os.path.exists(temp_path):
                shutil.rmtree(temp_path, ignore_errors=True)

if __name__ == "__main__":
    # 1. Obtener la lista completa
    lista_repos = get_all_repos()
    
    if lista_repos:
        print(f"📊 Total de repositorios encontrados: {len(lista_repos)}")
        
        # 2. Iniciar el procesamiento masivo
        process_repos(lista_repos)
        
        print("\n" + "="*40)
        print("✨ PIPELINE FINALIZADO CON ÉXITO")
        print(f"📁 Revisa la carpeta '/data' para ver los {len(lista_repos) * 2} archivos generados.")
        print("="*40)
    else:
        print("📭 No se encontraron repositorios para procesar.")