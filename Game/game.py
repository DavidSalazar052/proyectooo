import pygame
from Game.stats import Stats
from Game.render import Renderer
from clases_base.factory import PedidoFactory
import sys
import random
from Game.config import COLORS
import copy
import queue 

class Game: # creacion de la clase game para el main
    def __init__(self, mapa, jugador,jugador_Ia, paquetes, colors, fonts, cell_size, panel_width, window_size, assigned_slot=None):
        self.mapa = mapa
        self.jugador = jugador
        self.jugador_Ia = jugador_Ia
        self.paquetes = paquetes
        self.paquetes_copy = paquetes.copy()
        self.stats = Stats()
        self.colors = colors
        self.fonts = fonts
        self.cell_size = cell_size
        self.panel_width = panel_width
        self.auxiliar_paquetes = queue.Queue()
        self.screen = pygame.display.set_mode(window_size)
        self.clock = pygame.time.Clock()

        self.renderer = Renderer(self.screen, mapa, jugador,jugador_Ia, colors, fonts, panel_width, cell_size)
        self.show_debug = False
        self.duracion_clima_actual = random.randint(45, 60)
        self.tiempo_deadline_paquete = 120
        
    # Control de frecuencia de movimiento de la IA (cooldown en segundos)
        self.ia_move_cooldown = 1.0
        self._last_ia_move = pygame.time.get_ticks()  // 50
        self.ahora = pygame.time.get_ticks() // 50  # Control de tiempos
        self._last_paquete_spawn = self.ahora
        self._last_paquete_reset = self.ahora

        self.spawn_interval = 60
        # Normalizar control de tiempo de paquetes a segundos reales (ticks // 1000)
        self._last_tick_paquetes = pygame.time.get_ticks() // 1000   # ultimo segundo procesado
        self._last_tick_paquetes_ia = self._last_tick_paquetes   # Control de reducción por segundo para la ia (si se usa)
        self._save_manager = None # Save manager diferido
        self.assigned_slot = assigned_slot # Slot asignado fijo para esta sesión
        self._base_slot_time = 0 # Tiempo total acumulado del slot (partidas cargadas). Para partidas nuevas = 0

    def apply_loaded_time(self, seconds:int): #Fija el tiempo base cargado desde un slot (segundos ya transcurridos).
        
        try:
            self._base_slot_time = max(0, int(seconds))
        except Exception:
            self._base_slot_time = 0
        self.stats.tiempo_inicio = pygame.time.get_ticks() - 0  # Ajustar stats para que el diferencial siga siendo correcto respecto al base

    def get_total_elapsed(self): # tiempo total + el tiempo base de los slots
       
        return self._base_slot_time + self.stats.tiempo_actual

    def build_runtime(self):
        paquetes_mapa = [p for p in self.paquetes if self.mapa.package_verification(p.pickup[0], p.pickup[1])]
        paquetes_inv = list(getattr(self.jugador, 'paquetes', []))
        paquetes_futuros = list(self.paquetes_copy)
        spawn_started = bool(getattr(self, '_started', False))
        try:
            spawn_last_elapsed = float(getattr(self, '_last_paquete_spawn_elapsed', 0))
        except Exception:
            spawn_last_elapsed = 0.0
        return {
            'mapa': self.mapa,
            'jugador': self.jugador,
            'jugador_ia': self.jugador_Ia,
            'paquetes_mapa': paquetes_mapa,
            'paquetes_futuros': paquetes_futuros,
            'tiempo_transcurrido': self.get_total_elapsed(),
            'tiempo_limite': getattr(self.jugador.puntaje, 'tiempo_m', 900),
            'retrocesos': self.stats.retrocesos,
            'paquetes_recogidos': self.stats.paquetes_recogidos,
            'spawn_started': spawn_started,
            'spawn_last_elapsed': spawn_last_elapsed,
            'spawn_interval': int(getattr(self, 'spawn_interval', 60)),
        }

    def _ensure_save_manager(self): # llama el save manager para obtener sus datos 
        if self._save_manager is None:
            try:
                from data.save_manager import SaveManager
                self._save_manager = SaveManager()
            except Exception as e:
                print(f"[WARN] No se pudo inicializar SaveManager: {e}")
        return self._save_manager

    def _quick_save_full(self, slot=None): # guardado rapudo de cada uno de las instancias del game 
        sm = self._ensure_save_manager()
        if not sm:
            return
        # slot fijo por sesion si ya existe
        # seleccion inicial diferida si aun no asignado
        if self.assigned_slot is None:
            try:
                self.assigned_slot = sm.choose_slot_for_quick_save() if slot is None else slot
            except Exception as e_sel:
                print(f"[WARN] No se pudo elegir slot automáticamente: {e_sel}; usando 1")
                self.assigned_slot = 1
        slot = self.assigned_slot
        runtime = self.build_runtime()  # genera snapshot actual
        try:
            path = sm.save_full(slot, runtime)  # persistencia pickle runtime_v2
            # Actualizar scoreboard JSON (nombre + mejor puntaje)
            try:
                from data.puntajes_manager import PuntajesManager
                pm = PuntajesManager()
                # Obtener score actual score_base o score_final si existe
                puntaje_obj = getattr(self.jugador, 'puntaje', None)
                score_actual = 0.0
                if puntaje_obj is not None:
                    if hasattr(puntaje_obj, 'score_final') and puntaje_obj.score_final:
                        score_actual = float(puntaje_obj.score_final)
                    elif hasattr(puntaje_obj, 'score_base'):
                        try:
                            score_actual = float(puntaje_obj.score_base())
                        except Exception:
                            pass
                nombre = getattr(self.jugador, 'nombre_personaje', 'Jugador')
                pm.update_score(nombre, score_actual)
            except Exception as e_sb:
                print(f"[WARN] Scoreboard no actualizado: {e_sb}")
            try:
                score_log = f"score={score_actual:.1f}" if 'score_actual' in locals() else ''
            except Exception:
                score_log = ''
            #print(f" Guardado completo (v2) slot={slot} en {path} {score_log} + scoreboard JSON")
            # Mensaje visual delegado al Renderer
            try:
                msg = f"Guardado slot {slot}" + (f" ({score_log})" if score_log else '')
                if hasattr(self.renderer, 'show_temp_message'):
                    self.renderer.show_temp_message(msg, 2000, 'top', 'medium')
            except Exception:
                pass
        except Exception as e:
            print(f"[ERROR] Fallo guardando slot {slot}: {e}")

    def _get_deadline_paquete(self, paquete): # consigue el deadline
        return paquete.contador
    
    def _check_victory_condition(self): # verificacion de la condicion de victoria
        # Usar la lógica de victoria de la clase puntaje
        return self.jugador.puntaje.tiene_victoria()
    
    def _check_defeat_conditions(self): #  Verifica las condiciones de derrota
        # Derrota por reputación baja
        if self.jugador.puntaje.tiene_derrota():
            return "reputacion_baja"
        
        # Derrota por tiempo agotado sin cumplir meta
        if self.get_total_elapsed() >= 900:  # 15 minutos = 900 segundos
            if not self._check_victory_condition():
                return "tiempo_agotado"
        
        return None

    def inserccion_aleatoria_paquete(self): # insercion aleatoria del paquete en base a el packge insercion 
        # y un medio de respaldo de dos listas si la lista auxiliar esta vacia la vuelve a rellenar con la lista de paquetes del json
        # Usar tiempo lógico del juego para que respete estado tras guardado/carga
        now = self.get_total_elapsed()

        # Inicio inmediato SOLO para partidas nuevas (no cargadas)
        if not getattr(self, "_started", False):
            if self.paquetes_copy:  # primer paquete al iniciar partida nueva
                nuevo_paquete = self.paquetes_copy.pop(0)
                self.mapa.package_insercion(nuevo_paquete)
                if nuevo_paquete not in self.paquetes:
                    self.paquetes.append(nuevo_paquete)
                self._last_paquete_spawn_elapsed = now
                self._started = True
            return

        if not self.paquetes_copy: #si la lista esta vacia vuelve a hacer el recorrido obteniendo de nuevo a la lista original
            self.paquetes_copy = self.paquetes.copy()
            self._last_paquete_spawn_elapsed = now

        #
        if self.paquetes_copy and (now - self._last_paquete_spawn_elapsed) >= self.spawn_interval:
            nuevo_paquete = self.paquetes_copy.pop(0)
            self.mapa.package_insercion(nuevo_paquete)
            if nuevo_paquete not in self.paquetes:
                self.paquetes.append(nuevo_paquete)
            self._last_paquete_spawn_elapsed = now


    def run(self): # el run del juego
        running = False
        ultimo_cambio_clima = self.get_total_elapsed()
        while running != True:
            running = self._handle_events() 
            self._update_game_state()
            ultimo_cambio_clima = self._update_weather(ultimo_cambio_clima) 
            self.inserccion_aleatoria_paquete()
            self._render()                  
            self.clock.tick(60)
            self.time_out()
            self.update_jugador_ia()
            
            # Verificar condiciones de victoria/derrota
            if self._check_victory_condition():
                try:
                    total = self.get_total_elapsed()
                    self.jugador.puntaje.score_final = self.jugador.puntaje.score(total)
                except Exception:
                    pass
                return "victoria"
            
            derrota = self._check_defeat_conditions()
            if derrota == "reputacion_baja":
                try:
                    total = self.get_total_elapsed()
                    self.jugador.puntaje.score_final = self.jugador.puntaje.score(total)
                except Exception:
                    pass
                return "game_over_reputacion"
            elif derrota == "tiempo_agotado":
                try:
                    total = self.get_total_elapsed()
                    self.jugador.puntaje.score_final = self.jugador.puntaje.score(total)
                except Exception:
                    pass
                return "game_over_tiempo"

        return "quit"
    
    def update_jugador_ia(self): # movimiento de la ia con cooldown
        now = pygame.time.get_ticks() // 50
        try:
            cooldown = getattr(self, 'ia_move_cooldown', 1.0) # tiempo del cooldown
            last = getattr(self, '_last_ia_move', 0)
            if (now - last) >= cooldown:
                # Ejecuta una decisión/movimiento de IA
                self.jugador_Ia.mover(self.paquetes, self.mapa)
                self._last_ia_move = now # revisar
            else:
                # En cooldown: permitir recuperación de resistencia
                if hasattr(self.jugador_Ia, 'actualizar_resistencia'):
                    self.jugador_Ia.actualizar_resistencia(False) # revisar
        except Exception:
            # Ante cualquier fallo, no bloquea el loop
            pass


    def time_out(self): # time out / expiracion de paquetes 
        now = pygame.time.get_ticks() // 1000
        if now > self._last_tick_paquetes:
            for p in self.paquetes:
               if self.mapa.package_verification(p.pickup[0], p.pickup[1]):
                   p.reducir_conteo()
                   if p.contador <= 0:
                        self.jugador.reputacion.perder_paquete()
                        self.jugador_Ia.reputacion.perder_paquete()
                        #print(f"❌ PAQUETE PERDIDO: {p.id}")
                        #print(f"   Penalización aplicada: -$100")
                        #print(f"   Reputación: {self.jugador.reputacion.reputacion}/100")
                        x, y = p.pickup[0], p.pickup[1]
                        if self.mapa.tiles[y][x] == 'D':
                            self.mapa.tiles[y][x] = 'B'
                            p.resetear_conteo()
                        
               if p in self.jugador.paquetes:
                    p.reducir_conteo()
               if p in self.jugador_Ia.paquetes:
                    p.reducir_conteo()
                        
            self._last_tick_paquetes = now



    def _handle_events(self): # eventos que se muestran en el render en base a cada tecla de teclado
         for event in pygame.event.get():
           if event.type == pygame.QUIT:
               return True
           elif event.type == pygame.KEYDOWN:
               if event.key == pygame.K_ESCAPE:
                   return True
               elif event.key == pygame.K_SPACE:
                   if self.jugador.retroceder():
                       self.stats.registrar_retroceso()
               elif event.key == pygame.K_r:
                   self.show_debug = not self.show_debug
               elif event.key == pygame.K_o:
                   self._aceptar_paquete_cercano()
               elif event.key == pygame.K_p:
                   self._cancelar_paquete_cercano()
               elif event.key == pygame.K_i:
                   self.renderer.toggle_inventory()
               elif event.key == pygame.K_l:
                   self._quick_save_full(None)
                
         return False
    
    def _aceptar_paquete_cercano(self): # llama a el metodo del jugador para reocger el paquete
       self.jugador.intentar_recoger_paquete(self.mapa, self.paquetes)
    
    def _cancelar_paquete_cercano(self):
        paquete_cercano = self.jugador.detectar_paquete_por_distancia(self.paquetes,self.mapa)
        if paquete_cercano:
            x, y = paquete_cercano.pickup[0], paquete_cercano.pickup[1]
            if self.mapa.tiles[y][x] == 'D':
                self.mapa.tiles[y][x] = 'B'
            paquete_cercano.resetear_conteo()
            self.jugador.puntaje.reputacion.cancelar_pedido()

            
    def _update_game_state(self): # actualizacion del juego en general
        keys = pygame.key.get_pressed()
        self.jugador.mover(keys, self.paquetes, self.mapa, self.get_total_elapsed()) #
        

    def _update_weather(self, ultimo_cambio_clima): # actualizacion del clima
       delta_time = 1.0 / 60.0
       self.mapa.weather.update_transition(delta_time)
       
       if self.get_total_elapsed() >= ultimo_cambio_clima + self.duracion_clima_actual:
           self.mapa.weather.next_Stage()
           self.duracion_clima_actual = random.randint(45, 60)
           return self.get_total_elapsed()
       return ultimo_cambio_clima
    
    def _render(self): # render del game 
        self.renderer.draw(
            self.stats.tiempo_actual,  # HUD muestra solo tiempo de la sesión
            self.stats.retrocesos,
            self.paquetes,
            self.show_debug,
            self._get_deadline_paquete
        )
