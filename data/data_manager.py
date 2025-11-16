import json
import os
import requests
from datetime import datetime


class DataManager:
    # obtencion y lectura de la api (propuesto por la ia)
    def __init__(self, cache_dir="api_cache", data_dir="data"):
        self.cache_dir = cache_dir
        self.data_dir = data_dir
        self.api_base_url = "https://tigerds-api.kindflower-ccaf48b6.eastus.azurecontainerapps.io"

        # Crear directorio de cache si no existe
        os.makedirs(self.cache_dir, exist_ok=True)

    # creacion de un metodo llamado fallback el cual llama a a la cache si la
    # api se cae
    def load_json_with_fallback(self, cache_filename, fallback_filename):
        # Intenta cargar desde cache primero
        cache_path = os.path.join(self.cache_dir, cache_filename)
        if os.path.exists(cache_path):
            try:
                with open(cache_path, "r", encoding="utf-8") as f:
                    cached_data = json.load(f)
                    # Si tiene estructura con timestamp, extraer los datos
                    if isinstance(cached_data, dict) and 'data' in cached_data:
                        return cached_data['data']
                    # Si es formato antiguo, devolver directamente
                    return cached_data
            except Exception:
                pass

        # Si falla, carga desde archivos locales de fallback
        fallback_path = os.path.join(self.data_dir, fallback_filename)
        if os.path.exists(fallback_path):
            with open(fallback_path, "r", encoding="utf-8") as f:
                return json.load(f)

        return None

    def load_json(self, filename):  # carga/lectura del json
        # Metodo original para compatibilidad
        path = os.path.join(self.cache_dir, filename)
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    def load_mapa(self):  # Carga el mapa: primero intenta API, luego cache, finalmente fallback (sugerido por la ia)
        # 1. Intentar obtener desde API
        try:
            url = f"{self.api_base_url}/city/map"
            print(f"🌐 Intentando obtener mapa desde API...")
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            api_data = response.json()

            # Guardar en cache con timestamp
            self.save_mapa(api_data)
            print("✅ Mapa cargado desde API y guardado en cache")
            # Extraer los datos reales de la estructura
            return api_data.get(
                'data', api_data) if isinstance(
                api_data, dict) else api_data

        except Exception as e:
            print(f"❌ API no disponible: {e}")
            print("🔄 Intentando cargar desde cache/fallback...")

            # 2. Si falla API, usar cache/fallback
            data = self.load_json_with_fallback("mapa.json", "ciudad.json")
            if data:
                # Si viene del cache, extraer data.data, si es fallback
                # directo, devolverlo tal como está
                if 'data' in data and isinstance(data['data'], dict):
                    return data['data']
                return data
            return None

    # Carga los pedidos: primero intenta API, luego cache, finalmente fallback
    # (sugerido por la ia )
    def load_pedidos(self):
        # 1. Intentar obtener desde API
        try:
            url = f"{self.api_base_url}/city/jobs"
            print(f"🌐 Intentando obtener trabajos desde API...")
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            api_data = response.json()

            # Guardar en cache con timestamp para la fecha
            self.save_pedidos(api_data)
            print("✅ Trabajos cargados desde API y guardados en cache")
            # Extraer los datos reales de la estructura
            if isinstance(api_data, dict) and 'data' in api_data:
                return api_data['data']
            return api_data

        except Exception as e:
            print(f"❌ API no disponible: {e}")
            print("🔄 Intentando cargar desde cache/fallback...")

            # 2. Si falla API, usar cache/fallback
            data = self.load_json_with_fallback("jobs.json", "pedidos.json")
            if data:
                # Si viene del cache, extraer data.data, si es fallback
                # directo, devolverlo tal como está
                if 'data' in data and isinstance(
                        data['data'], dict) and 'data' in data['data']:
                    return data['data']['data']
                elif 'data' in data:
                    return data['data']
                return data
            return None

    def load_clima(self):  # "Carga el clima: primero intenta API, luego cache, finalmente fallback (sugerido por la ia)
        # 1. Intentar obtener desde API
        try:
            url = f"{self.api_base_url}/city/weather"
            print(f"🌐 Intentando obtener clima desde API...")
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            api_data = response.json()

            # Guardar en cache con timestamp
            self.save_clima(api_data)
            print("✅ Clima cargado desde API y guardado en cache")
            # Extraer los datos reales de la estructura
            if isinstance(api_data, dict) and 'data' in api_data:
                return api_data['data']
            return api_data

        except Exception as e:
            print(f"❌ API no disponible: {e}")
            print("🔄 Intentando cargar desde cache/fallback...")

            # 2. Si falla API, usar cache/fallback
            data = self.load_json_with_fallback("clima.json", "weather.json")
            if data:
                # Si viene del cache, extraer data.data, si es fallback
                # directo, devolverlo tal como está
                if 'data' in data and isinstance(
                        data['data'], dict) and 'data' in data['data']:
                    return data['data']['data']
                elif 'data' in data:
                    return data['data']
                return data
            return None

    # Guardar copias cacheadas de respuestas en /api_cache con fecha/hora
    # (sugerido por la ia)
    def save_json(self, data, filename):
        # Agregar timestamp a los datos
        cached_data = {
            "cached_at": datetime.now().isoformat(),
            "data": data
        }

        path = os.path.join(self.cache_dir, filename)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(cached_data, f, ensure_ascii=False, indent=2)

    def save_mapa(self, mapa_data):  # guardado del json
        # Guardado del mapa con timestamp
        self.save_json(mapa_data, "mapa.json")

    def save_pedidos(self, pedidos_data):  # guardado de los pedidos
        # Guardado de pedidos con timestamp
        self.save_json(pedidos_data, "jobs.json")

    def save_clima(self, clima_data):  # guardado del clima
        # Guardado de clima con timestamp
        self.save_json(clima_data, "clima.json")
