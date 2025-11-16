import os
import pickle
from dataclasses import dataclass
from typing import Optional, List, Dict, Any

PICKLE_MAGIC = b'PCKL'  # header fijo para validar archivos de guardado


@dataclass
class PlayerState:  # representacion minimizada solo para menu de carga
	nombre: str
	x: int
	y: int


class SaveManager:
	"""Gestion de guardados con pickle usando to_dict/from_dict de las clases."""

	def __init__(self, saves_dir: str = 'saves'):
		self.saves_dir = saves_dir  # directorio raiz de guardados
		os.makedirs(self.saves_dir, exist_ok=True)  # crea carpeta si falta

	# ---------------- paths ----------------
	def _slot_path(self, slot: int) -> str:
		if slot not in (1, 2, 3):  # validacion de rango
			raise ValueError('Slot invalido (1-3)')
		return os.path.join(self.saves_dir, f'slot{slot}.sav')  # ruta completa

	# ---------------- guardado basico ----------------
	def save_slot(self, slot: int, state: PlayerState):
		path = self._slot_path(slot)  # resuelve ruta
		payload = {  # estructura minima serializada
			'type': 'slot_basic',
			'nombre': state.nombre,
			'x': state.x,
			'y': state.y,
		}
		with open(path, 'wb') as f:  # abre binario
			f.write(PICKLE_MAGIC)  # escribe header
			pickle.dump(payload, f, protocol=pickle.HIGHEST_PROTOCOL)  # serializa
		return path  # retorna path por conveniencia

	def load_slot(self, slot: int) -> Optional[PlayerState]:
		path = self._slot_path(slot)  # ruta del slot
		if not os.path.exists(path):  # inexistente
			return None
		try:
			with open(path, 'rb') as f:  # abre lectura
				if f.read(4) != PICKLE_MAGIC:  # valida header
					return None
				obj = pickle.load(f)  # carga objeto
		except Exception:  # error -> None
			return None

		if isinstance(obj, dict) and obj.get('type') == 'slot_basic':  # caso basico
			return PlayerState(
				obj.get('nombre', ''),
				int(obj.get('x', 0)),
				int(obj.get('y', 0)),
			)

		if isinstance(obj, dict) and obj.get('type') == 'runtime_v2':  # extrae preview de runtime
			data = obj.get('data', {})
			jug = data.get('jugador', {})
			if isinstance(jug, dict):  # diccionario serializado
				nombre = jug.get('nombre_personaje') or jug.get('nombre') or ''
				return PlayerState(nombre, int(jug.get('x', 0)), int(jug.get('y', 0)))
		return None  # nada valido

	def list_slots(self) -> List[Optional[PlayerState]]:  # lista los 3 slots
		return [self.load_slot(s) for s in (1, 2, 3)]

	# ---------------- guardado completo ----------------
	def save_full(self, slot: int, runtime: Dict[str, Any]):
		path = self._slot_path(slot)  # ruta destino
		serial = self._runtime_to_serial(runtime)  # convierte objetos a dicts
		wrapper = {'type': 'runtime_v2', 'data': serial}  # marca tipo
		with open(path, 'wb') as f:
			f.write(PICKLE_MAGIC)  # header
			pickle.dump(wrapper, f, protocol=pickle.HIGHEST_PROTOCOL)  # dump
		return path

	def load_full_runtime(self, slot: int) -> Dict[str, Any]:
		path = self._slot_path(slot)  # ruta origen
		if not os.path.exists(path):  # inexistente
			raise FileNotFoundError('Slot inexistente')
		with open(path, 'rb') as f:
			if f.read(4) != PICKLE_MAGIC:  # valida header
				raise ValueError('Formato no valido')
			obj = pickle.load(f)  # lee wrapper
		if not (isinstance(obj, dict) and obj.get('type') == 'runtime_v2'):  # verifica tipo
			raise ValueError('Contenido no es runtime completo')
		return self._serial_to_runtime(obj['data'])  # reconstruye

	# ---------------- seleccion rapida ----------------
	def choose_slot_for_quick_save(self) -> int:
		for s in (1, 2, 3):  # busca libre
			if not os.path.exists(self._slot_path(s)):
				return s
		mtimes = []  # lista de tiempos
		for s in (1, 2, 3):
			try:
				mtimes.append((os.path.getmtime(self._slot_path(s)), s))  # agrega par
			except OSError:
				mtimes.append((float('inf'), s))  # fallback
		mtimes.sort(key=lambda x: x[0])  # mas antiguo primero
		return mtimes[0][1]  # retorna slot de menor mtime

	# ================= serializacion runtime =================
	def _runtime_to_serial(self, runtime: Dict[str, Any]) -> Dict[str, Any]:
		mapa = runtime['mapa']  # objeto mapa
		jugador = runtime['jugador']  # objeto jugador
		paquetes_mapa = runtime.get('paquetes_mapa', [])  # lista paquetes sueltos
		paquetes_inv = runtime.get('paquetes_inventario', [])  # lista inventario
		paquetes_futuros = runtime.get('paquetes_futuros', [])  # lista programados
		jugador_ia = runtime.get('jugador_ia')  # jugador IA (clave usada en Game.build_runtime)
		def as_dict(obj):  # helper generico
			if hasattr(obj, 'to_dict'):
				return obj.to_dict()
			if isinstance(obj, dict):
				return obj
			return {}

		return {  # estructura serializable final
			'mapa': as_dict(mapa),
			'jugador': as_dict(jugador),
			'jugador_ia': as_dict(jugador_ia),
			'paquetes_mapa': [as_dict(p) for p in paquetes_mapa],
			'paquetes_futuros': [as_dict(p) for p in paquetes_futuros],
			'tiempo_transcurrido': runtime.get('tiempo_transcurrido', 0),
			'tiempo_limite': runtime.get('tiempo_limite', 0),
			'retrocesos': runtime.get('retrocesos', 0),
			'paquetes_recogidos': runtime.get('paquetes_recogidos', 0),
			# Programación de spawn
			'spawn_started': runtime.get('spawn_started', False),
			'spawn_last_elapsed': runtime.get('spawn_last_elapsed', 0.0),
			'spawn_interval': runtime.get('spawn_interval', 60),
		}


	def _serial_to_runtime(self, data: Dict[str, Any]) -> Dict[str, Any]:
		from clases_base.mapa import Mapa  # import diferido evita ciclos
		from clases_base.jugador import Jugador, MovimientoFlechas  # idem
		from clases_base.pedidos import Packet  # idem

		mapa_data = data.get('mapa', {})  # diccionario mapa
		if hasattr(Mapa, 'from_dict'):  # reconstruccion segura
			mapa = Mapa.from_dict(mapa_data)
		else:
			mapa = mapa_data

		estrategia = MovimientoFlechas()  # estrategia por defecto
		jug_data = data.get('jugador', {})  # diccionario jugador
		if hasattr(Jugador, 'from_dict'):
			jugador = Jugador.from_dict(jug_data, estrategia=estrategia)
		else:
			jugador = jug_data

		def build_packets(lista):  # convierte lista de dicts a objetos Packet
			out = []
			for p in lista:
				if hasattr(Packet, 'from_dict'):
					try:
						out.append(Packet.from_dict(p))
					except Exception:  # ignora fallo individual
						pass
			return out

		paquetes_mapa = build_packets(data.get('paquetes_mapa', []))  # paquete sueltos
		paquetes_futuros = build_packets(data.get('paquetes_futuros', []))  # futuros
		# Reconstruir jugador_ia si viene en los datos
		jugador_ia = None
		try:
			jia_data = data.get('jugador_ia')
			if jia_data:
				# Crear instancia de estrategia basada en el nombre serializado
				try:
					from clases_base.Movimientos_IA import Dificultad_Facil, Dificultad_Media, Dificultad_Dificil
				except Exception:
					Dificultad_Facil = Dificultad_Media = Dificultad_Dificil = None
				estr_name = jia_data.get('estrategia') if isinstance(jia_data, dict) else None
				estr = None
				if estr_name == 'Dificultad_Facil' and Dificultad_Facil:
					estr = Dificultad_Facil()
				elif estr_name == 'Dificultad_Media' and Dificultad_Media:
					estr = Dificultad_Media()
				elif estr_name == 'Dificultad_Dificil' and Dificultad_Dificil:
					estr = Dificultad_Dificil()
				else:
					# Fallback razonable
					from clases_base.jugador import MovimientoFlechas
					estr = MovimientoFlechas()
				# Reconstruir objeto Jugador_IA
				from clases_base.Jugador_Ia import Jugador_IA
				if hasattr(Jugador_IA, 'from_dict') and isinstance(jia_data, dict):
					jugador_ia = Jugador_IA.from_dict(jia_data, estr)
				else:
					jugador_ia = jia_data
		except Exception:
			jugador_ia = None

		try:
			if hasattr(mapa, 'weather') and mapa.weather and getattr(mapa.weather, 'player', None) is None:
				mapa.weather.player = jugador  # type: ignore
		except Exception:
			pass

		return {  # runtime reconstruido
			'mapa': mapa,
			'jugador': jugador,
			'jugador_ia': jugador_ia,
			'paquetes_mapa': paquetes_mapa,
			'paquetes_futuros': paquetes_futuros,
			'tiempo_transcurrido': data.get('tiempo_transcurrido', 0),
			'tiempo_limite': data.get('tiempo_limite', 0),
			'retrocesos': data.get('retrocesos', 0),
			'paquetes_recogidos': data.get('paquetes_recogidos', 0),
			# Programación de spawn
			'spawn_started': data.get('spawn_started', True),
			'spawn_last_elapsed': data.get('spawn_last_elapsed', 0.0),
			'spawn_interval': data.get('spawn_interval', 60),
		}

