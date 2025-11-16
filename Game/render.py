import pygame
import os
import random as rnd   # usamos alias para evitar conflictos con nombres locales

import os
import pygame
# calse generada en base a prompts para el diseno


class Renderer:
    def __init__(self,screen,mapa,jugador,jugador_Ia,colors,fonts,panel_width,cell_size):
        self.screen = screen
        self.mapa = mapa
        self.jugador = jugador
        self.jugador_Ia = jugador_Ia
        self.colors = colors
        self.fonts = fonts
        self.panel_width = panel_width
        self.cell_size = cell_size

        self.mostrar_inventario = False  # estado inicial inventario oculto
        self._scale_cache = {}  # cache de versiones escaladas
        carpeta = os.path.join("images")  # carpeta base de sprites

        # cargar sprites base
        try:
            ruta_building = os.path.join(carpeta, "building.png")
            self.building_sprite_original = pygame.image.load(
                ruta_building).convert_alpha() if os.path.exists(ruta_building) else None
        except Exception:
            self.building_sprite_original = None

        try:
            ruta_park = os.path.join(carpeta, "parque.png")
            self.park_sprite_original = pygame.image.load(
                ruta_park).convert_alpha() if os.path.exists(ruta_park) else None
        except Exception:
            self.park_sprite_original = None

        # sprites para pickup y dropoff
        try:
            self.pickup_sprite_original = pygame.image.load(
                os.path.join(carpeta, "paquete_pickup.png")).convert_alpha()
        except Exception:
            self.pickup_sprite_original = None

        try:
            self.dropoff_sprite_original = pygame.image.load(
                os.path.join(carpeta, "paquete_dropout.png")).convert_alpha()
        except Exception:
            self.dropoff_sprite_original = None

        #  escalar al multiplo entero mas cercano
        def _scale_integer_multiple(orig_surf, target_cell):
            if orig_surf is None:
                return None
            orig_w, orig_h = orig_surf.get_size()
            factor = max(1, target_cell // orig_w)
            scaled_w = orig_w * factor
            scaled_h = orig_h * factor
            if scaled_w > target_cell or scaled_h > target_cell:
                ratio = min(target_cell / orig_w, target_cell / orig_h)
                scaled_w = max(1, int(orig_w * ratio))
                scaled_h = max(1, int(orig_h * ratio))
            return pygame.transform.scale(orig_surf, (scaled_w, scaled_h))

        self._scale_integer_multiple = _scale_integer_multiple

        # precalcular los medios escalados iniciales
        self.pickup_sprite = self._scale_integer_multiple(
            self.pickup_sprite_original, self.cell_size)
        self.dropoff_sprite = self._scale_integer_multiple(
            self.dropoff_sprite_original, self.cell_size)
        if self.building_sprite_original:
            self._scale_cache[(id(self.building_sprite_original), self.cell_size)] = self._scale_integer_multiple(
                self.building_sprite_original, self.cell_size)
        if self.park_sprite_original:
            self._scale_cache[(id(self.park_sprite_original), self.cell_size)] = self._scale_integer_multiple(
                self.park_sprite_original, self.cell_size)

        # Cámara / zoom
        self.camera_zoom = 1.0
        self.camera_zoom_target = 1.0
        self.camera_zoom_speed = 0.08
        self.camera_smooth = 0.15

        # Fuentes auxiliares
        try:
            self.small_font = self.fonts.get("small")
        except Exception:
            self.small_font = None

        # Weather / clima visual state
        self.move_delay = 0.1
        self.weather_icons = {}  # Lo mantendremos vacío, dibujaremos dinámicamente

        # Mensajes temporales (ej. popup de guardado)
        # Estructura: lista de dicts {surf, start, dur, pos, fade}
        self._temp_messages = []

    # ---------------------------
    # API pública de mensajes
    # ---------------------------
    def show_temp_message(
            self,
            texto: str,
            duration_ms: int = 2000,
            position: str = 'top',
            font_key: str = 'medium'):
        """Programa un mensaje temporal que se desvanece.

        position: 'top', 'center', 'bottom'
        """
        try:
            font = self.fonts.get(font_key) if isinstance(
                self.fonts, dict) else None
            if not font:
                return
            surf = font.render(texto, True, (255, 255, 255))
            msg = {
                'surf': surf,
                'start': pygame.time.get_ticks(),
                'dur': max(500, duration_ms),
                'position': position
            }
            self._temp_messages.append(msg)
        except Exception as e:
            print(f"[WARN] No se pudo crear mensaje temporal: {e}")

    # ---------------------------
    # Métodos publicos
    # ---------------------------

    def toggle_inventory(self):  # muestra el inventario detallado
        self.mostrar_inventario = not self.mostrar_inventario

    # dibuja las cosas del jugador estamina etc
    def draw(
        self,
        tiempo,
        retrocesos,
        paquetes,
        show_debug,
        deadline_converter):
        self.screen.fill(self.colors['background'])
        self._draw_map()
        self.jugador.dibujar(self.screen)
        self.jugador_Ia.dibujar(self.screen)

        # Weather overlay and info
        try:
            self._draw_weather_info()
        except Exception as e:
            print(f"Error dibujando clima: {e}")
            pass

        # Pasamos el tiempo de sesión (no el global) para el HUD
        self._draw_stamina_bar(tiempo)
        self._draw_stamina_bar_IA(tiempo)
        self._draw_weather_label()

        if self.mostrar_inventario:
            self._draw_inventory_screen()

        # Dibujar mensajes temporales encima del resto
        self._draw_temp_messages()

        pygame.display.flip()

    # ---------------------------
    # Métodos de dibujo del mapa
    # ---------------------------

    def _draw_map(self):  # dibujo del mapa
        """Dibuja todo el mapa celda por celda"""
        for y in range(self.mapa.height):
            for x in range(self.mapa.width):
                self._draw_tile(x, y)

    def _draw_tile(self, x, y):  # dibuja el tiles dek mapa segun tipo
        tile = self.mapa.tiles[y][x]
        color = self.colors.get(tile, (255, 255, 255))

        # Verificar área de entrega
        es_area_entrega, paquete_entregar = self._check_dropoff_area(x, y)
        if es_area_entrega:
            color = self.colors['Dropoff']

        rect = pygame.Rect(x * self.cell_size, y * self.cell_size,
                           self.cell_size, self.cell_size)
        pygame.draw.rect(self.screen, color, rect)

        # Dibujar según tipo
        if es_area_entrega:
            self._draw_dropoff(rect, paquete_entregar)
        elif tile == 'D':
            self._draw_pickup(rect)
        elif tile == 'B':
            self._draw_building(rect)
        elif tile == 'P':
            self._draw_park(rect)

    # ---------------------------
    # Métodos auxiliares
    # ---------------------------

    # Verifica si la celda es un área de entrega de algún paquete
    def _check_dropoff_area(self, x, y):

        for paquete in self.jugador.paquetes:
            if paquete.dropoff[0] == x and paquete.dropoff[1] == y:
                return True, paquete
        for paquete in self.jugador_Ia.paquetes:
            if paquete.dropoff[0] == x and paquete.dropoff[1] == y:
                return True, paquete
        return False, None

    def _draw_pickup(self, rect):  # Dibuja sprite de paquete pickup en la celda

        if self.pickup_sprite:
            sprite_rect = self.pickup_sprite.get_rect(center=rect.center)
            self.screen.blit(self.pickup_sprite, sprite_rect)

    def _draw_dropoff(self, rect, paquete=None):  # Dibuja sprite de dropoff
        pygame.draw.rect(self.screen, (255, 255, 255), rect, 3)
        if self.dropoff_sprite:
            sprite_rect = self.dropoff_sprite.get_rect(center=rect.center)
            self.screen.blit(self.dropoff_sprite, sprite_rect)

    def _draw_building(self, rect):  # Dibuja edificios
       # Dibuja un rectangulo que representa el borde del edificio
       pygame.draw.rect(self.screen, self.colors['border'], rect, 1)
       try:
           # Verifica si existe un sprite original del edificio
           if self.building_sprite_original:
               # Genera una clave unica basada en el id del sprite original y el tamaño de celda
               key = (id(self.building_sprite_original), self.cell_size)
               # Intenta recuperar el sprite escalado del cache
               sprite_escalado = self._scale_cache.get(key)
               # Si no existe en cache, lo escala y lo guarda
               if sprite_escalado is None:
                   sprite_escalado = self._scale_integer_multiple(
                       self.building_sprite_original, self.cell_size)
                   self._scale_cache[key] = sprite_escalado
               # Calcula la posicion para centrar el sprite en el rectangulo
               sprite_rect = sprite_escalado.get_rect(center=rect.center)
               # Dibuja (blit) el sprite escalado en la pantalla
               self.screen.blit(sprite_escalado, sprite_rect)
       except Exception:
           pass


    def _draw_park(self, rect):  # Dibuja parques
        pygame.draw.rect(self.screen, self.colors['border'], rect, 1)
        try:
            if self.park_sprite_original:
                key = (id(self.park_sprite_original), self.cell_size)
                sprite_escalado = self._scale_cache.get(key)
                if sprite_escalado is None:
                    sprite_escalado = self._scale_integer_multiple(
                        self.park_sprite_original, self.cell_size)
                    self._scale_cache[key] = sprite_escalado
                sprite_rect = sprite_escalado.get_rect(center=rect.center)
                self.screen.blit(sprite_escalado, sprite_rect)
        except Exception:
            pass

    # MÉTODOS DE CLIMA - VERSIÓN SIMPLIFICADA Y ROBUSTA

    def _draw_weather_info(self):
        #Dibuja un cuadro cuadrado con solo el nombre del clima centrado, borde blanco, sin iconos.
        condition = "clear"
        intensity = 0.5
        try:
            if hasattr(self.mapa, 'weather') and self.mapa.weather:
                condition = getattr(self.mapa.weather, 'current', 'clear')
                intensity = max(
                    0.0, min(
                        1.0, getattr(
                            self.mapa.weather, 'intensity', 0.5)))
        except Exception:
            pass

        if not self.small_font:
            return

        text_surf = self.small_font.render(
            condition.upper(), True, (240, 240, 255))

        # Lado del cuadro (pensado para futuras imágenes). Mínimo 80.
        base_side = 80
        side = max(
            base_side,
            text_surf.get_width() + 16,
            text_surf.get_height() + 16)

        margin_ext = 10
        box_x = margin_ext
        box_y = self.screen.get_height() - side - margin_ext

        surface = pygame.Surface((side, side), pygame.SRCALPHA)
        pygame.draw.rect(surface, (255, 255, 255), (0, 0, side, side), 2)

        text_x = (side - text_surf.get_width()) // 2
        text_y = (side - text_surf.get_height()) // 2
        surface.blit(text_surf, (text_x, text_y))
        self.screen.blit(surface, (box_x, box_y))

        # Efectos de clima sobre el mapa
        self._draw_weather_effects(condition, intensity)

    def _draw_weather_effects(self, condition, intensity):
        if condition == "clear":
            self._draw_sun_effect(intensity)
        elif condition == "clouds":
            self._draw_clouds_effect(intensity)
        elif condition == "rain_light":
            self._draw_rain_light_effect(intensity)
        elif condition == "rain":
            self._draw_rain_effect(intensity)
        elif condition == "storm":
            self._draw_storm_effect(intensity)
        elif condition == "fog":
            self._draw_fog_effect(intensity)
        elif condition == "wind":
            self._draw_wind_effect(intensity)
        elif condition == "heat":
            self._draw_heat_effect(intensity)
        elif condition == "cold":
            self._draw_cold_effect(intensity)

    # Soleado (overlay cálido + halo)
    def _draw_sun_effect(self, intensity):
        sun_surface = pygame.Surface(self.screen.get_size(), pygame.SRCALPHA)
        sun_color = (255, 235, 120, int(35 * intensity))  # amarillo cálido
        sun_surface.fill(sun_color)
        self.screen.blit(sun_surface, (0, 0))

        # Añadir un halo circular cerca del sol (arriba a la derecha)
        w, h = self.screen.get_size()
        halo = pygame.Surface((w, h), pygame.SRCALPHA)
        for i in range(3):
            alpha = int(20 * intensity / (i + 1))
            radius = 120 + i * 60
            pygame.draw.circle(
                halo, (255, 230, 130, alpha), (w - 80, 80), radius)
        self.screen.blit(halo, (0, 0))

    # Nubes / día nublado
    def _draw_clouds_effect(self, intensity):
        overlay = pygame.Surface(self.screen.get_size(), pygame.SRCALPHA)
        overlay.fill((180, 180, 200, int(80 * intensity)))  # gris azulado
        self.screen.blit(overlay, (0, 0)) #coloca un filtro tipo gris para dar efecto de nubalod

    # Lluvia ligera
    def _draw_rain_light_effect(self, intensity):
        rain_surface = pygame.Surface(self.screen.get_size(), pygame.SRCALPHA)
        w, h = self.screen.get_size() #obtengo el tamaño X y Y
        num_drops = int(80 * intensity) #obtengo una cantidad de gotas
        for _ in range(num_drops): #for infinito para simular una lluvia
            x = rnd.randint(0, w) # se obtienen un X y Y random cumpliendo el rango del mapa
            y = rnd.randint(0, h) #
            pygame.draw.line(rain_surface, (180, 180, 255, 120),
                             (x, y), (x + 1, y + 8), 1)
        self.screen.blit(rain_surface, (0, 0)) #se dibuja la linea dentro de la pantalla de pygame

    # Lluvia normal
    def _draw_rain_effect(self, intensity):
        rain_surface = pygame.Surface(self.screen.get_size(), pygame.SRCALPHA)
        w, h = self.screen.get_size() #obtengo el tamaño X y Y
        num_drops = int(150 * intensity)#obtengo una cantidad de gotas
        for _ in range(num_drops): #for infinito para simular una lluvia
            x = rnd.randint(0, w)# se obtienen un X y Y random cumpliendo el rango del mapa
            y = rnd.randint(0, h)
            pygame.draw.line(rain_surface, (150, 150, 255, 150),
                             (x, y), (x + 2, y + 12), 2)
        self.screen.blit(rain_surface, (0, 0))#se dibuja la linea dentro de la pantalla de pygame

    # Tormenta
    def _draw_storm_effect(self, intensity):
        # Más lluvia
        self._draw_rain_effect(min(1.0, intensity * 1.5)) #se reutiliza el metodo de lluvia
        # Relámpago ocasional (ráfaga blanca)
        if rnd.random() < 0.01 * intensity:
            flash = pygame.Surface(self.screen.get_size(), pygame.SRCALPHA)
            flash.fill((255, 255, 255, 180))
            self.screen.blit(flash, (0, 0)) #coloca un filtro para simular rayeria

    #  Niebla
    def _draw_fog_effect(self, intensity):
        fog_surface = pygame.Surface(self.screen.get_size(), pygame.SRCALPHA)
        fog_surface.fill((220, 220, 220, int(150 * intensity)))
        self.screen.blit(fog_surface, (0, 0)) #coloca un filtro para simular niebla

    #  Viento (ráfagas diagonales)
    def _draw_wind_effect(self, intensity):
        wind_surface = pygame.Surface(self.screen.get_size(), pygame.SRCALPHA)
        w, h = self.screen.get_size()#obtengo el tamaño X y Y
        num_lines = int(40 * intensity)#obtengo una cantidad de lineas
        for _ in range(num_lines):#for infinito para simular una lluvia
            x = rnd.randint(0, w)# se obtienen un X y Y random cumpliendo el rango del mapa
            y = rnd.randint(0, h)
            pygame.draw.line(wind_surface, (200, 240, 255, 100),
                             (x, y), (x + 20, y + 5), 2)
        self.screen.blit(wind_surface, (0, 0))#se dibuja la linea dentro de la pantalla de pygame

    #  Calor
    def _draw_heat_effect(self, intensity):
        heat_surface = pygame.Surface(self.screen.get_size(), pygame.SRCALPHA)
        heat_surface.fill((255, 140, 50, int(50 * intensity)))
        self.screen.blit(heat_surface, (0, 0))#se coloca un filtro para simular el calor

    #  Frío / nieve
    def _draw_cold_effect(self, intensity):
        cold_surface = pygame.Surface(self.screen.get_size(), pygame.SRCALPHA)
        cold_surface.fill((150, 200, 255, int(50 * intensity)))  # tinte frío
        w, h = self.screen.get_size()#se obtiene el x y y  del mapa
        num_flakes = int(40 * intensity)#numero de lineas
        for _ in range(num_flakes):#for infinito para colocar las libeas en la pantalla
            x = rnd.randint(0, w)#se obtienen x y y randoms
            y = rnd.randint(0, h)
            pygame.draw.circle(cold_surface, (255, 255, 255, 180), (x, y), 2)#se dibujan los circulos (nieve)
        self.screen.blit(cold_surface, (0, 0))

    # metodo de barra de estamina
    # Dibuja una barra de estamina en la parte superior de la pantalla
    def _draw_stamina_bar(self, tiempo_sesion=None):
        bar_width = 200
        bar_height = 20
        bar_x = 10
        bar_y = 10

        # Fondo de la barra
        bg_rect = pygame.Rect(bar_x, bar_y, bar_width, bar_height)
        pygame.draw.rect(self.screen, (40, 50, 50), bg_rect)
        pygame.draw.rect(self.screen, (100, 100, 100), bg_rect, 2)

        # Calcular el ancho de la barra de estamina
        stamina_percent = self.jugador.resistencia / 100.0
        fill_width = max(0, int((bar_width - 4) * stamina_percent))


        # Color de la barra (verde cuando alta, amarillo cuando media, rojo
        # cuando baja)
        if stamina_percent > 0.6:
            color = (45, 87, 44)  # Verde
        elif stamina_percent > 0.3:
            color = (214, 174, 1)  # Amarillo
        else:
            color = (255, 0, 0)  # Rojo

        # Barra de estamina
        if fill_width > 0:
            fill_rect = pygame.Rect(
                bar_x + 2, bar_y + 2, fill_width, bar_height - 4)
            pygame.draw.rect(self.screen, color, fill_rect)

        # Texto de estamina (solo enteros)
        if self.small_font:
            stamina_text = self.small_font.render(
                f"Energía: {int(self.jugador.resistencia)}/100", True, (255, 255, 255))
            text_rect = stamina_text.get_rect(
                center=(
                    bar_x + bar_width // 2,
                    bar_y + bar_height // 2))
            self.screen.blit(stamina_text, text_rect)
        # HUD adicional: Cash (progreso hacia victoria) y Reputación
        if hasattr(self.jugador, 'reputacion') and self.small_font:
            # Cash: usamos suma_pagos directo como progreso y 5000 como meta
            # (según tiene_victoria)
            cash_actual = int(
                getattr(
                    self.jugador.reputacion,
                    'suma_pagos',
                    0))
            cash_meta = 5000
            cash_text = self.small_font.render(
                f"Cash: {cash_actual}/{cash_meta}", True, (255, 255, 255))
            self.screen.blit(cash_text, (bar_x, bar_y + bar_height + 6))

            reputacion_val = int(
                getattr(
                    self.jugador.reputacion,
                    'reputacion',
                    0))
            rep_text = self.small_font.render(
                f"Reputacion: {reputacion_val}/100", True, (255, 255, 255))
            self.screen.blit(rep_text, (bar_x, bar_y + bar_height + 24))

        # Tiempo restante simple (usando ticks globales) arriba derecha
        #
        # Fuente para mostrar el temporizador arriba esquina derecha
        fuente_tiempo = self.fonts.get("medium", self.small_font)
        if fuente_tiempo and hasattr(self.jugador, 'puntaje'):  # Verificación de que existe puntaje
            # tiempo maximo permitido (default 900s si no esta definido)
            tiempo_max = int(getattr(self.jugador.puntaje, 'tiempo_m', 900))
            # si se pasa el tiempo de sesión lo usamos si no usamos ticks globales (segundos)
            transcurrido = int(tiempo_sesion) if tiempo_sesion is not None else pygame.time.get_ticks() // 1000
            # tiempo restante sin permitir valores negativos
            restante = max(0, tiempo_max - transcurrido)
            # conversión a formato minutos:segundos
            mins, secs = divmod(restante, 60)
            texto = f"Tiempo: {mins:02d}:{secs:02d}"  # Formato con ceros a la izquierda
            # render del texto (blanco puro)
            surf = fuente_tiempo.render(texto, True, (255, 255, 255))
            # posicionamiento arriba a la derecha con margen
            margin = 10
            x_pos = self.screen.get_width() - surf.get_width() - margin
            y_pos = margin
            # Fondo semi-transparente para mejorar legibilidad
            bg = pygame.Surface((surf.get_width() + 12, surf.get_height() + 8), pygame.SRCALPHA)
            bg.fill((20, 20, 25, 140))  # Tonalidad oscura translúcida
            # Borde blanco fino alrededor del fondo
            pygame.draw.rect(bg, (255, 255, 255), bg.get_rect(), 2)
            # Dibujar fondo ligeramente desplazado para un pequeño acolchado
            self.screen.blit(bg, (x_pos - 6, y_pos - 4))
            # Finalmente, dibujar el texto
            self.screen.blit(surf, (x_pos, y_pos))


        
        #IA- BARRA DE ESTAMINA
    def _draw_stamina_bar_IA(self, tiempo_sesion=None):
        bar_width = 200
        bar_height = 20
        bar_x = 250
        bar_y = 10

        # Fondo de la barra
        bg_rect = pygame.Rect(bar_x, bar_y, bar_width, bar_height)
        pygame.draw.rect(self.screen, (40, 50, 50), bg_rect)
        pygame.draw.rect(self.screen, (100, 100, 100), bg_rect, 2)

        # Calcular el ancho de la barra de estamina
        stamina_percent = self.jugador_Ia.resistencia / 100.0
        fill_width = max(0, int((bar_width - 4) * stamina_percent))


        # Color de la barra (verde cuando alta, amarillo cuando media, rojo
        # cuando baja)
        if stamina_percent > 0.6:
            color = (45, 87, 44)  # Verde
        elif stamina_percent > 0.3:
            color = (214, 174, 1)  # Amarillo
        else:
            color = (255, 0, 0)  # Rojo

        # Barra de estamina
        if fill_width > 0:
            fill_rect = pygame.Rect(
                bar_x + 2, bar_y + 2, fill_width, bar_height - 4)
            pygame.draw.rect(self.screen, color, fill_rect)

        # Texto de estamina (solo enteros)
        if self.small_font:
            stamina_text = self.small_font.render(
                f"Energía IA: {int(self.jugador_Ia.resistencia)}/100", True, (255, 255, 255))
            text_rect = stamina_text.get_rect(
                center=(
                    bar_x + bar_width // 2,
                    bar_y + bar_height // 2))
            self.screen.blit(stamina_text, text_rect)
        # HUD adicional: Cash (progreso hacia victoria) y Reputación
        if hasattr(self.jugador_Ia, 'reputacion') and self.small_font:
            # Cash: usamos suma_pagos directo como progreso y 5000 como meta
            # (según tiene_victoria)
            cash_actual = int(
                getattr(
                    self.jugador_Ia.reputacion,
                    'suma_pagos',
                    0))
            cash_meta = 5000
            cash_text = self.small_font.render(
                f"Cash: {cash_actual}/{cash_meta}", True, (255, 255, 255))
            self.screen.blit(cash_text, (bar_x, bar_y + bar_height + 6))

            reputacion_val = int(
                getattr(
                    self.jugador_Ia.reputacion,
                    'reputacion',
                    0))
            rep_text = self.small_font.render(
                f"Reputacion: {reputacion_val}/100", True, (255, 255, 255))
            self.screen.blit(rep_text, (bar_x, bar_y + bar_height + 24))

        # Tiempo restante simple (usando ticks globales) arriba derecha
        #
        # Fuente para mostrar el temporizador arriba esquina derecha
        fuente_tiempo = self.fonts.get("medium", self.small_font)
        if fuente_tiempo and hasattr(self.jugador_Ia, 'puntaje'):  # Verificación de que existe puntaje
            # tiempo maximo permitido (default 900s si no esta definido)
            tiempo_max = int(getattr(self.jugador_Ia.puntaje, 'tiempo_m', 900))
            # si se pasa el tiempo de sesión lo usamos si no usamos ticks globales (segundos)
            transcurrido = int(tiempo_sesion) if tiempo_sesion is not None else pygame.time.get_ticks() // 1000
            # tiempo restante sin permitir valores negativos
            restante = max(0, tiempo_max - transcurrido)
            # conversión a formato minutos:segundos
            mins, secs = divmod(restante, 60)
            texto = f"Tiempo: {mins:02d}:{secs:02d}"  # Formato con ceros a la izquierda
            # render del texto (blanco puro)
            surf = fuente_tiempo.render(texto, True, (255, 255, 255))
            # posicionamiento arriba a la derecha con margen
            margin = 10
            x_pos = self.screen.get_width() - surf.get_width() - margin
            y_pos = margin
            # Fondo semi-transparente para mejorar legibilidad
            bg = pygame.Surface((surf.get_width() + 12, surf.get_height() + 8), pygame.SRCALPHA)
            bg.fill((20, 20, 25, 140))  # Tonalidad oscura translúcida
            # Borde blanco fino alrededor del fondo
            pygame.draw.rect(bg, (255, 255, 255), bg.get_rect(), 2)
            # Dibujar fondo ligeramente desplazado para un pequeño acolchado
            self.screen.blit(bg, (x_pos - 6, y_pos - 4))
            # Finalmente, dibujar el texto
            self.screen.blit(surf, (x_pos, y_pos))

    # BARRA DE CLIMA / etiqueta compacta
    def _draw_weather_label(self):
        """(Obsoleto) Método mantenido por compatibilidad; ya no dibuja nada."""
        return

    def _draw_inventory_screen(self):
        """Panel lateral mostrando paquetes ordenados por prioridad y tiempo restante."""
        # Modulo de inventarip
        panel_w = 260
        panel_h = self.screen.get_height() - 20
        x = self.screen.get_width() - panel_w - 10
        y = 10

        surface = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
        surface.fill((20, 20, 28, 210))
        pygame.draw.rect(surface, (90, 90, 120), (0, 0, panel_w, panel_h), 2)

        title = self.fonts["medium"].render(
            "INVENTARIO", True, (255, 255, 255))
        surface.blit(title, (10, 8))
        subt = self.fonts["small"].render(
            "I para cerrar", True, (180, 180, 180))
        surface.blit(subt, (10, 30))

        line_h = 40
        start_y = 60

        if not self.jugador.paquetes:
            # Estado vacío: mostrar un un inventario vacio cuando no hay paquetes
            vacio = self.fonts["small"].render(
                "(Sin paquetes)", True, (160, 160, 160))
            surface.blit(vacio, (10, start_y))
        else:
            # Ordenar por prioridad (1 alta, 2 media, 3 baja) y luego por
            paquetes_orden = sorted(
                self.jugador.paquetes, key=lambda p: (
                    p.priority, p.contador))
            max_visibles = (panel_h - start_y - 80) // line_h
            for idx, paquete in enumerate(paquetes_orden[:max_visibles]):
                py = start_y + idx * line_h
                # Fondo de cada fila (contenedor visual del paquete)
                pygame.draw.rect(
                    surface, (35, 35, 50), (5, py, panel_w - 10, line_h - 4), border_radius=4)

                # Color prioridad: 1 café, 2 azul, 3 aquamarina
                if paquete.priority == 1:
                    pcolor = (120, 72, 0)
                elif paquete.priority == 2:
                    pcolor = (0, 80, 200)
                else:
                    pcolor = (0, 200, 180)
                pygame.draw.rect(surface, pcolor, (10, py + 6, 14, 14))
                pygame.draw.rect(
                    surface, (255, 255, 255), (10, py + 6, 14, 14), 1)

                # id unico de los paquetes
                id_text = self.fonts["small"].render(
                    paquete.id, True, (255, 255, 255))
                surface.blit(id_text, (30, py + 4))

                # Pago (valor del paquete)
                # CUANTIFICACION PAGO UNITARIO
                pago_text = self.fonts["small"].render(
                    f"$ {paquete.payout}", True, (0, 255, 120))
                surface.blit(
                    pago_text, (panel_w - pago_text.get_width() - 12, py + 4))

                # Tiempo mm:ss
                # normaliza formato
                if paquete.contador > 0: #positiva (Entrega temprana o a tiempo)
                    mins = int(paquete.contador // 60)
                    secs = int(paquete.contador % 60)
                    t_txt = f"{mins:02d}:{secs:02d}"
                    color = (255, 255, 255)  # blanco
                else:                        #negativa (Entrega tardia)
                   mins = int(abs(paquete.contador) // 60)
                   secs = int(abs(paquete.contador) % 60)
                   t_txt = f"-{mins:02d}:{secs:02d}"
                   color = (255, 50, 50)  # rojo

                tiempo_text = self.fonts["small"].render(t_txt, True, color)
                surface.blit(tiempo_text, (30, py + 20))

                # Destino coordenadas 
                dest_text = self.fonts["small"].render(
                    f"→ {paquete.dropoff}", True, (170, 170, 170))
                surface.blit(dest_text, (90, py + 20))

        # Resumen abajo
        total_peso = sum(p.weight for p in self.jugador.paquetes)  # suma total de peso de los paquetes
        total_valor = sum(p.payout for p in self.jugador.paquetes)  # suma total del valor (pago) de los paquetes
        resumen_y = panel_h - 62  # posicion vertical base del bloque de resumen
        sum1 = self.fonts["small"].render(
            f"Paqs: {len(self.jugador.paquetes)}", True, (255, 255, 255))  # cantidad de paquetes
        sum2 = self.fonts["small"].render(
            f"Peso: {total_peso}/{self.jugador.capacidad_max}", True, (255, 255, 255))  # peso actual vs capacidad maxima
        sum3 = self.fonts["small"].render(
            f"Valor: ${total_valor}", True, (255, 255, 255))  # valor acumulado de los paquetes
        surface.blit(sum1, (10, resumen_y))  # dibuja linea de cantidad
        surface.blit(sum2, (10, resumen_y + 16))  # dibuja linea de peso
        surface.blit(sum3, (10, resumen_y + 32))  # dibuja linea de valor

        self.screen.blit(surface, (x, y))  # finalmente coloca el panel en pantalla

    # ---------------------------
    # Mensajes temporales
    # ---------------------------
    def _draw_temp_messages(self):  # dibuja mensajes temporales con desvanecimiento
        if not self._temp_messages:  # si no hay mensajes activos
            return  # salir temprano
        now = pygame.time.get_ticks()  # tiempo actual en ms
        restantes = []  # lista para mensajes aun vigentes
        for msg in self._temp_messages:  # iterar cada mensaje programado
            elapsed = now - msg['start']  # tiempo transcurrido desde que aparecio
            dur = msg['dur']  # duracion total configurada
            if elapsed >= dur:  # si ya supero su duracion
                continue  # descartar no se agrega a restantes
            ratio = 1.0 - (elapsed / dur)  # factor restante para calcular alpha
            try:
                surf = msg['surf'].copy()  # copia del surface para no mutar original
                alpha = max(0, min(255, int(255 * ratio)))  # alpha proporcional restante
                surf.set_alpha(alpha)  # aplica transparencia
            except Exception:  # en caso de fallo se usa surface original
                surf = msg['surf']
            rect = surf.get_rect()  # rect para posicionar el mensaje
            # Posicionamiento segun configuracion
            if msg['position'] == 'top':  # parte superior
                rect.centerx = self.screen.get_width() // 2  # centrado horizontal
                rect.y = 20  # margen superior
            elif msg['position'] == 'center':  # centro de pantalla
                rect.center = (
                    self.screen.get_width() // 2,
                    self.screen.get_height() // 2)  # coordenadas centrales
            else:  # bottom (parte inferior)
                rect.centerx = self.screen.get_width() // 2  # centrado horizontal
                rect.bottom = self.screen.get_height() - 40  # margen inferior
            bg = pygame.Surface(  # fondo para mejorar legibilidad
                (rect.width + 24, rect.height + 14), pygame.SRCALPHA)
            bg.fill((0, 0, 0, 120))  # relleno semi transparente oscuro
            bg_rect = bg.get_rect(center=rect.center)  # alinea fondo con el texto
            self.screen.blit(bg, bg_rect)  # dibuja fondo
            self.screen.blit(surf, rect)  # dibuja el texto del mensaje
            restantes.append(msg)  # conservar mensaje porque sigue vigente
        self._temp_messages = restantes  # actualiza lista filtrada
