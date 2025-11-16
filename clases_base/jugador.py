import pygame
import abc
import math
from queue import LifoQueue
import heapq
from abc import ABC, abstractmethod
from clases_base.Reputacion import Reputacion
from clases_base.pedidos import Packet  # si hay error resolver
from clases_base.Puntaje import puntaje
import os
# revisar ese metodo


class Jugador:
    def __init__(self, x, y, estrategia):
        self.nombre_personaje = ""
        self.x = x
        self.y = y
        self.vel = 5
        self.estrategia = estrategia
        self.color = (0, 128, 255)
        self.radio = 20
        self.peso = 0
        self.capacidad_max = 5
        self.movimientos = LifoQueue()  # pila para los movimientos realizados
        self.paquetes = []  # lista para recoger paquetes
        self.resistencia = 100
        self.stage = None
        self.climate_intensity = 1.0  # Intensidad del clima actual
        # Sistema de puntaje
        self.reputacion = Reputacion()
        self.puntaje = puntaje(self.reputacion)
        # Eventos para el sistema de reputación
        self.paquete_recogido_evento = None
        self.paquete_entregado_evento = None
        # bloqueo por agotamiento: cuando la resistencia llega a 0 se activa
        # y el jugador no puede moverse hasta recuperar por encima del umbral
        self._blocked_from_zero = False
        self.exhaust_block_threshold = 30  # porcentaje mínimo para levantar bloqueo
        # sprites
        # esto es la ruta de las imagenes
        ruta_imagenes = os.path.join("images")
        self.sprites = {
            "up": pygame.transform.scale(
                pygame.image.load(
                    os.path.join(
                        ruta_imagenes,
                        "up_moto.png")),
                # imagen
                (30, 30)  # escala
            ),
            "down": pygame.transform.scale(
                pygame.image.load(
                    os.path.join(
                        ruta_imagenes,
                        "down_moto.png")),
                (30, 30)
            ),
            "left": pygame.transform.scale(
                pygame.image.load(
                    os.path.join(
                        ruta_imagenes,
                        "left_moto.png")),
                (30, 30)
            ),
            "right": pygame.transform.scale(
                pygame.image.load(
                    os.path.join(
                        ruta_imagenes,
                        "right_moto.png")),
                (30, 30)
            ),

        }
        self.current_sprite = self.sprites["down"]  # posicion default

    def update(self, stage, intensity=1.0):  # actualiza la resistencia en base a la intensidad
        self.stage = stage
        self.climate_intensity = intensity

    # recoleccion de paquetes en base a su prioridad
    def recoger_paquete(self, paquete, tiempo_actual=0):
        if self.peso + paquete.weight <= self.capacidad_max:
            # Registrar tiempo de recogida
            paquete.tiempo_recogida = tiempo_actual
            heapq.heappush(self.paquetes, paquete) #se ingresa en la cola de prioridad
            self.peso += paquete.weight #aumenta el paquete
            return True
        return False

    # Calcula la velocidad actual considerando peso, estado de resistencia y
    # clima segun enuncaido
    def get_velocidad_actual(self):
        factor_peso = max(0.3, 1.0 - (self.peso * 0.15))

        # Factor de estado basado en resistencia
        estado = self.get_estado_resistencia()
        if estado == "Normal":
            factor_estado = 1.0
        elif estado == "Cansado":
            factor_estado = 0.8  # velocidad ×0.8
        else:  # Exhausto
            factor_estado = 0.0  # no se mueve

        # Factor de clima segun multiplicadores especificados para el jugador
        # en base a el clima solicitado
        multiplicadores_clima = {
            'clear': 1.00,
            'clouds': 0.98,
            'rain_light': 0.90,
            'rain': 0.85,
            'storm': 0.75,
            'fog': 0.88,
            'wind': 0.92,
            'heat': 0.90,
            'cold': 0.92
        }
        # factor del clima para el movimiento del jugador
        factor_clima_base = multiplicadores_clima.get(self.stage, 1.0)

        # aqui se obtieene el valor de la intensidad del clima para el pj
        intensity_factor = getattr(self, 'climate_intensity', 1.0)
        if self.stage == 'clear':
            # Clear no se ve afectado por intensidad
            factor_clima = factor_clima_base
        else:
            # Para otros climas, la intensidad determina que tan cerca del
            # factor base estamos
            factor_clima = 1.0 + (factor_clima_base - 1.0) * intensity_factor

        # Factor de reputación: +3% velocidad si reputación ≥ 90
        factor_reputacion = 1.03 if self.reputacion.reputacion >= 90 else 1.0

        velocidad_actual = int(
            self.vel *
            factor_peso *
            factor_estado *
            factor_clima *
            factor_reputacion)
        return max(0, velocidad_actual)

    def puede_moverse(self):  # retorna false o true si posee estamina para verificar movimiento
        # Si hubo un bloqueo por llegar a 0, solo permitir movimiento cuando
        # la resistencia supera el umbral exhaust_block_threshold
        if getattr(self, '_blocked_from_zero', False):
            if self.resistencia > getattr(self, 'exhaust_block_threshold', 30):
                # recuperar: quitar bloqueo
                self._blocked_from_zero = False
                return True
            return False
        # comportamiento por defecto
        return self.resistencia > 0

    # se mejora la actualizacion de la resistencia en base a el clima
    def actualizar_resistencia(self, en_movimiento: bool):
        if en_movimiento:
            gasto = 0.5
            if self.peso > 3:
                gasto += 0.2 * (self.peso - 3)

            gasto_clima = 0
            intensity_factor = getattr(self, 'climate_intensity', 1.0)

            if self.stage == 'clear':
                gasto_clima = 0
            elif self.stage == 'clouds':
                gasto_clima = 0.05 * intensity_factor
            elif self.stage == 'rain_light':
                gasto_clima = 0.1 * intensity_factor
            elif self.stage == 'rain':
                gasto_clima = 0.15 * intensity_factor
            elif self.stage == 'storm':
                gasto_clima = 0.3 * intensity_factor
            elif self.stage == 'fog':
                gasto_clima = 0.08 * intensity_factor
            elif self.stage == 'wind':
                gasto_clima = 0.1 * intensity_factor
            elif self.stage == 'heat':
                gasto_clima = 0.2 * intensity_factor
            elif self.stage == 'cold':
                gasto_clima = 0.12 * intensity_factor
            elif self.stage is None:
                pass

            gasto += gasto_clima
            self.resistencia = max(0.0, self.resistencia - gasto)
            # Si cae a 0, activar bloqueo (solo cuando llega a 0)
            if self.resistencia <= 0:
                self.resistencia = 0.0
                self._blocked_from_zero = True
            self.resistencia = round(self.resistencia, 2)
        else:
            recuperacion = 5.0 / 60
            self.resistencia = min(100.0, self.resistencia + recuperacion)
            # Si estaba bloqueado y ya superó el umbral, quitar bloqueo
            if getattr(self, '_blocked_from_zero', False) and self.resistencia > getattr(self, 'exhaust_block_threshold', 30):
                self._blocked_from_zero = False
            self.resistencia = round(self.resistencia, 2)

    def get_estado_resistencia(self):  # consigue el estado de la energia
        if self.resistencia > 30:
            return "Normal"
        elif self.resistencia > 0:
            return "Cansado"
        else:
            return "Exhausto"

    def detectar_paquete_por_distancia(
            self, paquetes_en_mapa, mapa, distancia_max=30):
        # deteccion de paquetes apartir de distancia ecluidiana (prupuesto por
        # la ia como la mejor opcion)
        cell_size = 20
        paquete_mas_cercano = None
        menor_distancia = float('inf')

        for paquete in paquetes_en_mapa:
            # Eje x
            paquete_pixel_x = paquete.pickup[0] * cell_size + cell_size // 2
            # Eje y
            paquete_pixel_y = paquete.pickup[1] * cell_size + cell_size // 2
            #aplicacion de la formula
            distancia = math.sqrt((self.x - paquete_pixel_x)
                                  ** 2 + (self.y - paquete_pixel_y)**2)
            if distancia < menor_distancia: #verificacion para obtener el paquete de menor rango
                menor_distancia = distancia
                paquete_mas_cercano = paquete
        #verificacion de si cumple cierta distancia y de si existe dentro del mapa y se obtiene
        if menor_distancia <= distancia_max and mapa.package_verification(
                paquete_mas_cercano.pickup[0], paquete_mas_cercano.pickup[1]):
            return paquete_mas_cercano #retorna el objeto a recoger (pickup)
        return None

    # recoleccion del paquete
    def intentar_recoger_paquete(self, mapa, lista_paquetes, tiempo_actual=0):
        paquete_cercano = self.detectar_paquete_por_distancia(
            lista_paquetes, mapa) #obtiene el paquete mas cercano

        if paquete_cercano:
            #verificacion de si el paquete se logro ingresar a la cola de prioridad
            if self.recoger_paquete(paquete_cercano, tiempo_actual): 
                x, y = paquete_cercano.pickup[0], paquete_cercano.pickup[1]
                # Restaurar la casilla original del paquete
                if mapa.tiles[y][x] == 'D':
                    mapa.tiles[y][x] = 'B'  # Restaurar a edificio
                return paquete_cercano  # Retornamos el paquete recogido
            else:
                return None  #capacidad llena
        return None          #paquete no existente
 
    # se entrega en una forma inversa apartir de la distancia ecluidiana
    def detectar_Entregar_paquete_por_distancia(self, distancia_max=50):
        cell_size = 20
        if self.paquetes == []:
            return None
        paquete = self.paquetes[0]
        # Eje X
        paquete_pixel_x = paquete.dropoff[0] * cell_size + cell_size // 2
        # Eje Y
        paquete_pixel_y = paquete.dropoff[1] * cell_size + cell_size // 2
        #Se utiliza la formula
        distancia = math.sqrt((self.x - paquete_pixel_x)
                              ** 2 + (self.y - paquete_pixel_y)**2)
        #verificacion de si cumple cierto rango
        if paquete and distancia <= distancia_max:
            return paquete
        return None

    def intentar_entregar_paquete(self, mapa):  # entrega del paquete
        paquete_cercano = self.detectar_Entregar_paquete_por_distancia()
        if paquete_cercano:
            self.paquetes.remove(paquete_cercano)#e saca del inventario del jugador
            self.reputacion.registrar_entrega(paquete_cercano)#se registra el paquete para obtener la reputacion
            self.peso -= paquete_cercano.weight
            self.paquete_entregado_evento = paquete_cercano 
            return paquete_cercano  
        return None

    def mover(self, teclas, lista_Paquetes, mapa=None, tiempo_actual=0):
        # Verificar si puede moverse (solo cuando resistencia > 0)
        if not self.puede_moverse():
            # Solo actualizar resistencia (recuperación) sin moverse
            self.actualizar_resistencia(False)
            return

        posicion_pasada = (self.x, self.y) #se guarda la posicion pasada en una pila
        self.estrategia.mover(
            self,
            teclas,
            lista_Paquetes,
            mapa,
            tiempo_actual)

        en_movimiento = (
            self.x != posicion_pasada[0] or self.y != posicion_pasada[1])

        # Actualizar resistencia según si se movió o no
        self.actualizar_resistencia(en_movimiento)

        if en_movimiento:
            posicion_pasada_string = f"{posicion_pasada[0]}-{posicion_pasada[1]}"
            self.movimientos.put(posicion_pasada_string)

    def retroceder(self):
        if not self.movimientos.empty():
            string_m = self.movimientos.get()  # Obtener ultimo movimiento
            partes = string_m.split("-")

            # Restaurar posición anterior
            self.x = int(partes[0])
            self.y = int(partes[1])

    def set_Sprites(self, direction):  # consigue los sprites del personaje
        if direction in self.sprites:
            self.current_sprite = self.sprites[direction]

    def dibujar(self, ventana):  # dibuja al jugador en la ventana
        ventana.blit(self.current_sprite,
                     (self.x - self.current_sprite.get_width() // 2,
                      self.y - self.current_sprite.get_height() // 2))

    # ----- Serialización -----
    def to_dict(self):
        # Convertimos la pila en una lista (de abajo hacia arriba)
        movimientos_list = list(self.movimientos.queue)
        return {
            'nombre_personaje': self.nombre_personaje,
            'x': self.x,
            'y': self.y,
            'vel': self.vel,
            'peso': self.peso,
            'capacidad_max': self.capacidad_max,
            'resistencia': self.resistencia,
            'stage': self.stage,
            'climate_intensity': self.climate_intensity,
            'blocked_from_zero': getattr(self, '_blocked_from_zero', False),
            'exhaust_block_threshold': getattr(self, 'exhaust_block_threshold', 30),
            'reputacion': self.reputacion.to_dict() if hasattr(self.reputacion, 'to_dict') else {},
            'puntaje': self.puntaje.to_dict() if hasattr(self.puntaje, 'to_dict') else {},
            'movimientos': movimientos_list,  # ← agregamos la pila serializada
            'paquetes_inventario': [p.to_dict() for p in self.paquetes],
        }

    @classmethod
    def from_dict(cls, data, estrategia):
        from clases_base.Reputacion import Reputacion
        from clases_base.Puntaje import puntaje

        obj = cls(data.get('x', 0), data.get('y', 0), estrategia)
        obj.nombre_personaje = data.get('nombre_personaje', '')
        obj.vel = data.get('vel', 5)
        obj.peso = data.get('peso', 0)
        obj.capacidad_max = data.get('capacidad_max', 5)
        obj.resistencia = data.get('resistencia', 100)
        obj.stage = data.get('stage')
        obj.climate_intensity = data.get('climate_intensity', 1.0)
        # reconstruir lista de paquetes en inventario
        paquetes_list = data.get('paquetes_inventario', [])
        obj.paquetes = []
        for p_data in paquetes_list:
            paquete_obj = Packet.from_dict(p_data) if hasattr(Packet, 'from_dict') else Packet(0, 0, (0, 0), (0, 0), 0)
            obj.paquetes.append(paquete_obj)

        # Restaurar bloqueo y umbral si vienen en los datos
        obj._blocked_from_zero = data.get('blocked_from_zero', False)
        obj.exhaust_block_threshold = data.get('exhaust_block_threshold', 30)

        # Reconstruir reputación y puntaje
        rep_data = data.get('reputacion', {})
        obj.reputacion = Reputacion.from_dict(rep_data) if hasattr(Reputacion, 'from_dict') else Reputacion()
        punt_data = data.get('puntaje', {})
        obj.puntaje = puntaje.from_dict(punt_data, obj.reputacion) if hasattr(puntaje, 'from_dict') else puntaje(obj.reputacion)

        # Reconstruir pila de movimientos
        movimientos_list = data.get('movimientos', [])
        obj.movimientos = LifoQueue()
        for mov in movimientos_list:
            obj.movimientos.put(mov)

        return obj


class MovimientoStrategy(ABC):  # movimientos o esrategia de movimientos
    @abstractmethod
    def mover(
            self,
            jugador,
            teclas,
            lista_Paquetes,
            mapa=None,
            tiempo_actual=0):
        pass


class MovimientoFlechas(
        MovimientoStrategy):  # estrategia para el movimiento del mini tigre
    def mover(
            self,
            jugador,
            teclas,
            lista_Paquetes,
            mapa=None,
            tiempo_actual=0):
        cell_size = 20

        # VERIFICACION OBLIGATORIA: respetar bloqueo por agotamiento
        if not jugador.puede_moverse():
            return

        velocidad_actual = jugador.get_velocidad_actual()

        # Segunda verificación: si velocidad = 0, tampoco se mueve
        if velocidad_actual == 0:
            return

        nueva_x, nueva_y = jugador.x, jugador.y
        # teclas de movimiento para el mini tigre
        if teclas[pygame.K_LEFT] or teclas[pygame.K_a]:
            nueva_x -= velocidad_actual
            jugador.set_Sprites("left")
        elif teclas[pygame.K_RIGHT] or teclas[pygame.K_d]:
            nueva_x += velocidad_actual
            jugador.set_Sprites("right")
        elif teclas[pygame.K_UP] or teclas[pygame.K_w]:
            nueva_y -= velocidad_actual
            jugador.set_Sprites("up")
        elif teclas[pygame.K_DOWN] or teclas[pygame.K_s]:
            nueva_y += velocidad_actual
            jugador.set_Sprites("down")

        if mapa:  # verificacion en el mapa para saber si es un edicion calle o parque en base a este metodo
            grid_x = int(nueva_x // cell_size)
            grid_y = int(nueva_y // cell_size)

            if (0 <= grid_x < mapa.width and 0 <= grid_y < mapa.height and mapa.street_verification(
                    grid_x, grid_y)):  # este el cual verifica la calle como tal en el mapa de la api
                jugador.x, jugador.y = nueva_x, nueva_y
            elif mapa.street_verification(grid_x, grid_y) is False:
                jugador.intentar_entregar_paquete(mapa)
        else:
            jugador.x, jugador.y = nueva_x, nueva_y
