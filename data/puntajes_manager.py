import os
import json
from typing import List, Dict, Optional


class PuntajesManager:  # guardado del json para los puntajes del jugador
    def __init__(self, path: str = os.path.join("data", "puntajes.json")):
        self.path = path
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        if not os.path.exists(self.path):
            self._write([])

    # lectura de los puntajes del json (creado por la ia)
    def _read(self) -> List[Dict]:
        try:
            with open(self.path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if isinstance(
                        data, dict) and 'puntajes' in data:  # migracion formato viejo
                    return data['puntajes']
                if not isinstance(data, list):
                    return []
                return data
        except FileNotFoundError:
            return []
        except json.JSONDecodeError:
            return []

    # escritura de los puntajes (creado por la ia )
    def _write(self, data: List[Dict]):
        with open(self.path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    # esto lo que hace es actualizar o mejorar el score y a su vez ordenarlo
    def update_score(self, nombre: str, score: float) -> Dict:
        nombre = (nombre or '').strip() or 'Jugador'
        scores = self._read()
        # Buscar existente (lineal, lista pequeña normalmente)
        found: Optional[Dict] = None
        for entry in scores:
            if entry.get('nombre') == nombre:
                found = entry
                break
        if found:
            if score > float(found.get('score', 0)):
                found['score'] = float(score)
        else:
            scores.append({'nombre': nombre, 'score': float(score)})
        # Ordenar descendente antes de escribir (estético)
        scores.sort(key=lambda e: e.get('score', 0), reverse=True)
        self._write(scores)
        return next(e for e in scores if e['nombre'] == nombre)

    # agrega los puntajes y llama a su actualizar puntos
    def agregar_puntaje(self, nombre: str, score: int):
        self.update_score(nombre, score)

    # devuelve una lista con los primeros elementos hasta el limite establecido
    def top(self, limit: int = 10) -> List[Dict]:
        scores = self._read()
        return scores[:limit]

    def limpiar(self):  # limpia los puntajes
        self._write([])
