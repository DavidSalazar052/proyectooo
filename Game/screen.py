import pygame
from Game.config import COLORS, FONT_LARGE, FONT_MEDIUM, FONT_SMALL, WINDOW_SIZE


class ResultScreen: #pantalla de resultado de GameOver o GameWin
# definiendo las variables de la pantalla
    def __init__(self, screen, resultado, game, jugador):
        self.screen = screen
        self.resultado = resultado
        self.game = game
        self.jugador = jugador
        self.running = True

        # Configuración según el resultado
        if resultado == "victoria": # si posee la condicion de victoria 
            self.bg_color = (0, 20, 0)  # Verde
            self.title_color = (100, 255, 100)
            self.title_text = "¡VICTORIA!"
            self.message = "¡Has alcanzado la meta de ingresos!"
        else: #agarra las condiciones de perdida
            self.bg_color = (20, 0, 0)  # Rojo
            self.title_color = (255, 100, 100)
            self.title_text = "GAME OVER"
            if resultado == "game_over_reputacion":
                self.message = "¡Has perdido toda tu reputación!"
            else:  # game_over_tiempo
                self.message = "¡Se ha agotado el tiempo!"

        self.button_color = (
            60, 200, 60) if resultado == "victoria" else (
            200, 60, 60)
        self.button_hover_color = (
            90, 255, 90) if resultado == "victoria" else (
            255, 90, 90)
        self.text_color = (255, 255, 255)

        self.title_font = FONT_LARGE
        self.stats_font = FONT_SMALL
        self.button_font = FONT_MEDIUM

        self.restart_button = pygame.Rect(
            WINDOW_SIZE[0] // 2 - 120, WINDOW_SIZE[1] - 120, 240, 60
        )

        self.estadisticas = self._generar_estadisticas()

    def _generar_estadisticas(self):
        """Genera las estadísticas basadas en el resultado del juego"""
        # definiendo las variables de la pantalla
        tiempo_actual = pygame.time.get_ticks() // 1000
        reputacion = self.jugador.reputacion
        puntaje_obj = self.jugador.puntaje

        # Atributos derivados
        # Preferimos leer los contadores desde Reputacion (fuente de verdad)
        #se leen los datos desde reputación o puntaje según disponibilidad
        entregas_tempranas = getattr(reputacion, 'entregas_tempranas', getattr(puntaje_obj, 'entregas_tempranas', 0))
        entregas_a_tiempo = getattr(reputacion, 'entregas_a_tiempo', getattr(puntaje_obj, 'entregas_a_tiempo', 0))
        entregas_tardias = getattr(reputacion, 'entregas_tardias', 0)
        cancelaciones = getattr(reputacion, 'penalizaciones', 0)
        entregas_exitosas = getattr(reputacion, 'entregas_exitosas', 0)
        # diccionarios de estadisticas
        base_stats = {
            'puntaje_final': puntaje_obj.score(tiempo_actual),
            'entregas': entregas_exitosas,  # total exitosas (desde reputacion)
            'tiempo': tiempo_actual if self.resultado != "game_over_tiempo" else 900,
            'reputacion': reputacion.reputacion,
            'cancelaciones': cancelaciones,
        }
        # si es victoria se añaden extras
        if self.resultado == "victoria":
            base_stats.update({
                'entregas_totales': entregas_exitosas,
                'entregas_a_tiempo': entregas_a_tiempo,
                'entregas_tempranas': entregas_tempranas,
                'entregas_tardias': entregas_tardias,
                'bonus_tiempo': puntaje_obj.calcular_bonus_tiempo(tiempo_actual)
            })

        return base_stats

    def _draw_stats(self): #dibuja las estadisticas en pantalla
    # definiendo las variables de la pantalla
        stats_y = 220
        line_height = 30

        if self.resultado == "victoria":
            stats = [
                f"Puntaje Final: ${self.estadisticas.get('puntaje_final', 0):.1f}",
                # ELIMINAR: f"Meta alcanzada: {self.estadisticas.get('meta',
                # '$0')}",
                f"Entregas Totales: {self.estadisticas.get('entregas_totales', 0)}",
                f"Entregas a Tiempo: {self.estadisticas.get('entregas_a_tiempo', 0)}",
                f"Entregas Tempranas: {self.estadisticas.get('entregas_tempranas', 0)}",
                f"Tiempo Total: {self.estadisticas.get('tiempo', 0)}900s",
                f"Cancelaciones: {self.estadisticas.get('cancelaciones', 0)}",
                f"Reputación Final: {self.estadisticas.get('reputacion', 0)}/100",
                f"Bonificación por Tiempo: ${self.estadisticas.get('bonus_tiempo', 0):.1f}"
            ]
        else:
            stats = [
                f"Puntaje Final: ${self.estadisticas.get('puntaje_final', 0):.1f}",
                # ELIMINAR: f"Meta requerida: {self.estadisticas.get('meta',
                # '$0')}",
                f"Entregas Exitosas: {self.estadisticas.get('entregas', 0)}",
                f"Tiempo Jugado:{self.estadisticas.get('tiempo', 0)}/900s",
                f"Reputación Final: {self.estadisticas.get('reputacion', 0)}/100",
                f"Cancelaciones: {self.estadisticas.get('cancelaciones', 0)}",
            ]

        for stat in stats:
            stat_text = self.stats_font.render(stat, True, self.text_color)
            stat_rect = stat_text.get_rect(
                center=(WINDOW_SIZE[0] // 2, stats_y))
            self.screen.blit(stat_text, stat_rect)
            stats_y += line_height

    def run(self):
        """Muestra la pantalla de resultados y devuelve la acción: 'restart' o 'quit'"""
        clock = pygame.time.Clock()
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return "quit"
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        return "quit"
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if self.restart_button.collidepoint(event.pos):
                        return "restart"

            # Draw background
            self.screen.fill(self.bg_color)

            # Title
            title_surf = self.title_font.render(
                self.title_text, True, self.title_color)
            title_rect = title_surf.get_rect(center=(WINDOW_SIZE[0] // 2, 80))
            self.screen.blit(title_surf, title_rect)

            # Message
            msg_surf = self.button_font.render(
                self.message, True, self.text_color)
            msg_rect = msg_surf.get_rect(center=(WINDOW_SIZE[0] // 2, 130))
            self.screen.blit(msg_surf, msg_rect)

            # Estadísticas
            self._draw_stats()

            # Botón de reinicio
            mouse_pos = pygame.mouse.get_pos()
            is_hover = self.restart_button.collidepoint(mouse_pos)
            color = self.button_hover_color if is_hover else self.button_color
            pygame.draw.rect(self.screen, color, self.restart_button)
            btn_text = self.button_font.render("REINICIAR", True, (0, 0, 0))
            btn_rect = btn_text.get_rect(center=self.restart_button.center)
            self.screen.blit(btn_text, btn_rect)

            pygame.display.flip()
            clock.tick(30)


#Star screen modificiada con Dificultad incluida para la IA
# --- Start screen with difficulty selection ---
class StartScreen: # pantalla principal al iniciar el juego
    """Menú principal con opciones New Game / Load Game / Ranking / Exit"""
    #Con la implementacion de la IA, se requierio que la pantalla de carga pudiese tener un selector de 
    #dificultad, esto para que a la hora de llegar al Strategy de movimiento_ia supiera cual iba a ser la complejidad 
    #del algoritmo a usar 

    def __init__(self, screen): # definiendo las variables de la pantalla 
        self.screen = screen
        self.title_font = FONT_LARGE
        self.sub_font = FONT_MEDIUM
        self.menu_font = FONT_MEDIUM
        self.small_font = FONT_SMALL
        self.bg_color = (18, 18, 22)
        self.title_color = (0, 255, 140)
        self.shadow_color = (0, 80, 40)
        self.menu_color = (230, 230, 230)
        self.menu_hover = (255, 190, 60)
        self.menu_active_bg = (45, 45, 55)
        
        # Colores personalizados para cada dificultad
        self.difficulty_easy_color = (100, 255, 100)      # Verde para Easy
        self.difficulty_medium_color = (255, 255, 100)    # Amarillo para Medium
        self.difficulty_hard_color = (255, 100, 100)      # Rojo para Hard
        self.difficulty_hover = (255, 200, 100)           # Color naranja al hacer hover
        
        self.options = ["New Game", "Load Game", "Ranking", "Exit"]
        self.difficulties = ["Easy", "Medium", "Hard"]
        self.selected = 0
        self.difficulty_selected = 0  # 0=Easy, 1=Medium, 2=Hard
        self.spacing = 70
        self.top_menu_y = 260
        self.logo_y = 110
        self.difficulty_y = 200  # Posición Y para mostrar la dificultad
        self.running = True
        self.selecting_difficulty = False  # Estado para saber si estamos seleccionando dificultad
        self.selected_difficulty = "Easy"  # Dificultad por defecto

    def get_difficulty(self): # este metodo es unicamente el que determina cual es la dificultad selecciona
        """Retorna la dificultad seleccionada en español"""
        if self.selected_difficulty == "Easy":
            return "facil"
        elif self.selected_difficulty == "Medium":
            return "media"
        elif self.selected_difficulty == "Hard":
            return "dificil"
        else:
            return "facil"  # Por defecto 

    def _get_difficulty_color(self, difficulty):
        """Retorna color según la dificultad"""
        if difficulty == "Easy":
            return self.difficulty_easy_color
        elif difficulty == "Medium":
            return self.difficulty_medium_color
        elif difficulty == "Hard":
            return self.difficulty_hard_color
        else:
            return self.difficulty_easy_color

    def run(self):# el metodo run ejecuta la pantalla 
        clock = pygame.time.Clock()
        while True: # se mantiene true en el while (infinito)
            for event in pygame.event.get():
                if event.type == pygame.QUIT: # eventos en pantalla dependiendo de la tecla que presiones
                    return "exit"
                elif event.type == pygame.KEYDOWN: 
                    if self.selecting_difficulty:
                        # Navegación en selección de dificultad
                        if event.key in (pygame.K_LEFT, pygame.K_a):
                            self.difficulty_selected = (self.difficulty_selected - 1) % len(self.difficulties)
                        elif event.key in (pygame.K_RIGHT, pygame.K_d):
                            self.difficulty_selected = (self.difficulty_selected + 1) % len(self.difficulties)
                        elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                            # Confirmar selección de dificultad y empezar nuevo juego
                            self.selected_difficulty = self.difficulties[self.difficulty_selected]
                            self.selecting_difficulty = False
                            return "new_game"
                        elif event.key == pygame.K_ESCAPE:
                            # Cancelar selección de dificultad
                            self.selecting_difficulty = False
                    else:
                        # Navegación normal del menú
                        if event.key in (pygame.K_UP, pygame.K_w):
                            self.selected = (self.selected - 1) % len(self.options)
                        elif event.key in (pygame.K_DOWN, pygame.K_s):
                            self.selected = (self.selected + 1) % len(self.options)
                        elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                            option = self._map_option(self.options[self.selected])
                            if option == "new_game":
                                # Al seleccionar "New Game", activamos la selección de dificultad
                                self.selecting_difficulty = True # aca se activa el selector de dificultad
                            else:
                                return option
                        elif event.key == pygame.K_ESCAPE:
                            return "exit"
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    mx, my = event.pos
                    
                    if self.selecting_difficulty: #este es el selector de cuadros para la dificultad.
                        # Manejar clic en flechas de dificultad
                        left_arrow, right_arrow = self._difficulty_arrows_rects()
                        if left_arrow.collidepoint(mx, my):
                            self.difficulty_selected = (self.difficulty_selected - 1) % len(self.difficulties)
                        elif right_arrow.collidepoint(mx, my):
                            self.difficulty_selected = (self.difficulty_selected + 1) % len(self.difficulties)
                        # Confirmar con clic en el texto de dificultad
                        difficulty_rect = self._difficulty_rect()
                        if difficulty_rect.collidepoint(mx, my):
                            self.selected_difficulty = self.difficulties[self.difficulty_selected]
                            self.selecting_difficulty = False
                            return "new_game"
                    else:
                        # Manejar clic en opciones del menú
                        for idx, rect in enumerate(self._menu_rects()):
                            if rect.collidepoint(mx, my):
                                if self.options[idx] == "New Game":
                                    self.selecting_difficulty = True
                                else:
                                    return self._map_option(self.options[idx])

            # Actualizar selección por hover
            mx, my = pygame.mouse.get_pos()
            if not self.selecting_difficulty:
                for idx, rect in enumerate(self._menu_rects()):
                    if rect.collidepoint(mx, my):
                        self.selected = idx
                        break

            self._draw()
            pygame.display.flip()
            clock.tick(60)

    def _map_option(self, opt): # opciones en  la pantalla principal 
        return {
            "New Game": "new_game",
            "Load Game": "load_game",
            "Ranking": "ranking",
            "Exit": "exit"
        }[opt]

    def _menu_rects(self):
        rects = []
        for i, opt in enumerate(self.options):
            text_surf = self.menu_font.render(opt, True, (255, 255, 255))
            rect = text_surf.get_rect(
                center=(
                    WINDOW_SIZE[0] //
                    2,
                    self.top_menu_y +
                    i *
                    self.spacing))
            rect.inflate_ip(40, 20)
            rects.append(rect)
        return rects

    def _difficulty_rect(self):
        """Devuelve el rectángulo donde se muestra la dificultad seleccionada"""
        text = f"Difficulty: {self.difficulties[self.difficulty_selected]}"
        text_surf = self.menu_font.render(text, True, (255, 255, 255))
        rect = text_surf.get_rect(center=(WINDOW_SIZE[0] // 2, self.difficulty_y))
        rect.inflate_ip(60, 20)
        return rect

    def _difficulty_arrows_rects(self):
        """Devuelve los rectángulos para las flechas de selección de dificultad"""
        difficulty_rect = self._difficulty_rect()
        
        # Flecha izquierda
        left_arrow = pygame.Rect(0, 0, 30, 30)
        left_arrow.center = (difficulty_rect.left - 30, self.difficulty_y)
        
        # Flecha derecha
        right_arrow = pygame.Rect(0, 0, 30, 30)
        right_arrow.center = (difficulty_rect.right + 30, self.difficulty_y)
        
        return left_arrow, right_arrow

    def _draw_title(self): #dibuja el titulo de inicio de CourierQuest
        # Efecto tipo "Minecraft" sencillo: sombra + texto principal + contorno
        # ligero simulado
        title_text = "Courier Quest Parte II"
        edition = "(Tiger Edition)"
        # Sombra
        shadow = self.title_font.render(title_text, True, self.shadow_color)
        shadow_rect = shadow.get_rect(
            center=(
                WINDOW_SIZE[0] // 2 + 4,
                self.logo_y + 4))
        self.screen.blit(shadow, shadow_rect)
        # Principal
        main = self.title_font.render(title_text, True, self.title_color)
        main_rect = main.get_rect(center=(WINDOW_SIZE[0] // 2, self.logo_y))
        self.screen.blit(main, main_rect)
        # Edition below
        ed_surf = self.sub_font.render(edition, True, (255, 180, 0))
        ed_rect = ed_surf.get_rect(
            center=(
                WINDOW_SIZE[0] // 2,
                self.logo_y + 70))
        self.screen.blit(ed_surf, ed_rect)

    def _draw_difficulty_selection(self):
        """Dibuja la interfaz de selección de dificultad"""
        # Fondo semitransparente
        overlay = pygame.Surface(WINDOW_SIZE, pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        self.screen.blit(overlay, (0, 0))
        
        # Título
        title = self.sub_font.render("Select Difficulty", True, self.title_color)
        title_rect = title.get_rect(center=(WINDOW_SIZE[0] // 2, self.difficulty_y - 60))
        self.screen.blit(title, title_rect)
        
        # Flecha izquierda
        left_arrow, right_arrow = self._difficulty_arrows_rects()
        mx, my = pygame.mouse.get_pos()
        
        # Dibujar flecha izquierda
        left_color = self.difficulty_hover if left_arrow.collidepoint(mx, my) else self._get_difficulty_color(self.difficulties[self.difficulty_selected])
        pygame.draw.polygon(self.screen, left_color, [
            (left_arrow.centerx + 5, left_arrow.centery - 8),
            (left_arrow.centerx + 5, left_arrow.centery + 8),
            (left_arrow.centerx - 5, left_arrow.centery)
        ])
        
        # Dibujar dificultad actual (clicable)
        difficulty_rect = self._difficulty_rect()
        hovered = difficulty_rect.collidepoint(mx, my)
        bg_color = (60, 60, 80) if hovered else self.menu_active_bg
        pygame.draw.rect(self.screen, bg_color, difficulty_rect, border_radius=8)
        text = f"Difficulty: {self.difficulties[self.difficulty_selected]}"
        text_color = self.difficulty_hover if hovered else self._get_difficulty_color(self.difficulties[self.difficulty_selected])
        text_surf = self.menu_font.render(text, True, text_color)
        text_rect = text_surf.get_rect(center=difficulty_rect.center)
        self.screen.blit(text_surf, text_rect)
        
        # Dibujar flecha derecha
        right_color = self.difficulty_hover if right_arrow.collidepoint(mx, my) else self._get_difficulty_color(self.difficulties[self.difficulty_selected])
        pygame.draw.polygon(self.screen, right_color, [
            (right_arrow.centerx - 5, right_arrow.centery - 8),
            (right_arrow.centerx - 5, right_arrow.centery + 8),
            (right_arrow.centerx + 5, right_arrow.centery)
        ])
        
        # Instrucciones
        hint = self.small_font.render(
            "←/→ para cambiar • Clic o ENTER para confirmar • ESC para cancelar",
            True,
            (200, 200, 200))
        hint_rect = hint.get_rect(
            center=(
                WINDOW_SIZE[0] // 2,
                self.difficulty_y + 60))
        self.screen.blit(hint, hint_rect)

    def _draw(self):
        self.screen.fill(self.bg_color)
        self._draw_title()
        
        if self.selecting_difficulty:
            self._draw_difficulty_selection()
        else:
            # Mostrar dificultad seleccionada actualmente
            diff_text = f"Difficulty: {self.selected_difficulty}"
            diff_color = self._get_difficulty_color(self.selected_difficulty)
            diff_surf = self.small_font.render(diff_text, True, diff_color)
            diff_rect = diff_surf.get_rect(center=(WINDOW_SIZE[0] // 2, self.difficulty_y))
            self.screen.blit(diff_surf, diff_rect)
            
            # Dibujar menú principal
            mouse_pos = pygame.mouse.get_pos()
            for idx, rect in enumerate(self._menu_rects()):
                hovered = rect.collidepoint(mouse_pos) or idx == self.selected
                if hovered:
                    pygame.draw.rect(
                        self.screen,
                        self.menu_active_bg,
                        rect,
                        border_radius=8)
                text_col = self.menu_hover if hovered else self.menu_color
                label = self.menu_font.render(self.options[idx], True, text_col)
                label_rect = label.get_rect(center=rect.center)
                self.screen.blit(label, label_rect)
            
            hint = self.small_font.render(
                "↑/↓ o W/S para navegar • ENTER para seleccionar • ESC para salir",
                True,
                (140, 140, 140))
            hint_rect = hint.get_rect(
                center=(
                    WINDOW_SIZE[0] // 2,
                    WINDOW_SIZE[1] - 40))
            self.screen.blit(hint, hint_rect)

class RankingScreen: # pantalla que muestra resultado de jugadores y sus posiciones
    # definiendo las variables de la pantalla
    def __init__(
            self,
            screen,
            puntajes_path='data/puntajes.json',
            max_items=10):
        self.screen = screen
        self.path = puntajes_path
        self.max_items = max_items
        self.title_font = FONT_LARGE
        self.item_font = FONT_MEDIUM
        self.small_font = FONT_SMALL
        self.bg = (15, 15, 18)
        self.accent = (255, 180, 0)
        self.text = (230, 230, 230)

    def _load_scores(self):
        import json
        import os
        if not os.path.exists(self.path):
            return []
        try:
            with open(self.path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            # Soportar formato nuevo (lista) o viejo (dict)
            if isinstance(data, list):
                arr = data
            elif isinstance(data, dict) and 'puntajes' in data:
                arr = data['puntajes']
            else:
                arr = []
            arr = sorted(arr, key=lambda x: x.get('score', 0), reverse=True)
            return arr[:self.max_items]
        except Exception:
            return []

    def run(self):# el metodo run ejecuta la pantalla 
        clock = pygame.time.Clock()
        scores = self._load_scores()
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return
                elif event.type == pygame.KEYDOWN:
                    if event.key in (
                            pygame.K_ESCAPE,
                            pygame.K_RETURN,
                            pygame.K_SPACE):
                        return
            self.screen.fill(self.bg)
            title = self.title_font.render("RANKING", True, self.accent)
            self.screen.blit(
                title, title.get_rect(
                    center=(
                        WINDOW_SIZE[0] // 2, 80)))
            if not scores:
                empty = self.item_font.render(
                    "No hay puntajes registrados", True, self.text)
                self.screen.blit(
                    empty,
                    empty.get_rect(
                        center=(
                            WINDOW_SIZE[0] //
                            2,
                            WINDOW_SIZE[1] //
                            2)))
            else:
                base_y = 170
                line_h = 48
                for idx, s in enumerate(scores):
                    nombre = s.get('nombre', 'Anon')
                    score = s.get('score', 0)
                    line = f"{idx+1:>2}. {nombre:<12}  $ {score}"
                    surf = self.item_font.render(line, True, self.text)
                    self.screen.blit(
                        surf, (WINDOW_SIZE[0] // 2 - 220, base_y + idx * line_h))
            hint = self.small_font.render(
                "ESC / ENTER para volver", True, (160, 160, 160))
            self.screen.blit(
                hint,
                hint.get_rect(
                    center=(
                        WINDOW_SIZE[0] //
                        2,
                        WINDOW_SIZE[1] -
                        40)))
            pygame.display.flip()
            clock.tick(60)


class LoadGameScreen: # pantalla de carga de opciones antes de iniciar una partida 
    def __init__(self, screen, save_manager_cls=None):
        from data.save_manager import SaveManager
        self.screen = screen
        self.SaveManager = save_manager_cls or SaveManager
        self.manager = self.SaveManager()
        self.title_font = FONT_LARGE
        self.item_font = FONT_MEDIUM
        self.small_font = FONT_SMALL
        self.bg = (16, 16, 20)
        self.accent = (0, 200, 160)
        self.text = (230, 230, 230)
        self.slots = self.manager.list_slots()
        self.selected = 0

    def run(self):# se mantiene true en el while (infinito)
        clock = pygame.time.Clock()
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return None
                elif event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                        return None
                    elif event.key in (pygame.K_UP, pygame.K_w):
                        self.selected = (self.selected - 1) % 3
                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        self.selected = (self.selected + 1) % 3
                    elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        slot_num = self.selected + 1
                        # Intentar primero reconstrucción runtime v2; si falla,
                        # fallback a v1
                        loaded = self._try_full_runtime(slot_num)
                        return loaded
                    elif event.unicode in ('1', '2', '3'):
                        num = int(event.unicode)
                        return self._try_full_runtime(num)
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    mx, my = event.pos
                    for idx, rect in enumerate(self._slot_rects()):
                        if rect.collidepoint(mx, my):
                            return self._try_full_runtime(idx + 1)

            mx, my = pygame.mouse.get_pos()
            for idx, rect in enumerate(self._slot_rects()):
                if rect.collidepoint(mx, my):
                    self.selected = idx
                    break

            self._draw()
            pygame.display.flip()
            clock.tick(60)

    def _slot_rects(self):
        rects = []
        base_y = 180
        w, h = 500, 90
        for i in range(3):
            rect = pygame.Rect(
                WINDOW_SIZE[0] // 2 - w // 2, base_y + i * (h + 30), w, h)
            rects.append(rect)
        return rects

    def _draw(self):
        self.screen.fill(self.bg)
        title = self.title_font.render("LOAD GAME", True, self.accent)
        self.screen.blit(
            title,
            title.get_rect(
                center=(
                    WINDOW_SIZE[0] //
                    2,
                    80)))
        for idx, rect in enumerate(self._slot_rects()):
            hovered = (idx == self.selected)
            pygame.draw.rect(
                self.screen, (40, 60, 70) if hovered else (
                    30, 35, 40), rect, border_radius=10)
            pygame.draw.rect(
                self.screen, self.accent if hovered else (
                    90, 90, 90), rect, 2, border_radius=10)
            estado = self.slots[idx]
            if estado:
                line1 = self.item_font.render(
                    f"Slot {idx+1}: {estado.nombre}", True, (250, 250, 250))
                line2 = self.small_font.render(
                    f"Posición: ({estado.x}, {estado.y})", True, (200, 200, 200))
            else:
                line1 = self.item_font.render(
                    f"Slot {idx+1}: (Vacío)", True, (180, 180, 180))
                line2 = self.small_font.render(
                    "Presiona ENTER para volver", True, (120, 120, 120))
            self.screen.blit(line1, (rect.x + 24, rect.y + 18))
            self.screen.blit(line2, (rect.x + 24, rect.y + 54))
        hint = self.small_font.render(
            "↑/↓ o clic para seleccionar • ENTER cargar • ESC volver", True, (150, 150, 150))
        self.screen.blit(
            hint,
            hint.get_rect(
                center=(
                    WINDOW_SIZE[0] //
                    2,
                    WINDOW_SIZE[1] -
                    40)))

    def _try_full_runtime(self, slot_num):
        """Carga usando solo nuevo formato pickle.
        """
        import os
        path = self.manager._slot_path(slot_num)
        if not os.path.exists(path):
            return None
        # Primero intentar runtime completo
        try:
            runtime = self.manager.load_full_runtime(slot_num)
            return {'type': 'runtime_v2', 'slot': slot_num, 'data': runtime}
        except Exception:
            pass
        # Luego intentar estado básico
        try:
            return self.manager.load_slot(slot_num)
        except Exception:
            return None


class InstructionsScreen:
    """Pantalla intermedia que muestra las instrucciones de control antes de iniciar el juego."""

    def __init__(self, screen):
        self.screen = screen
        self.title_font = FONT_LARGE
        self.text_font = FONT_MEDIUM
        self.small_font = FONT_SMALL
        self.bg_color = (25, 25, 25)
        self.text_color = (240, 240, 240)
        self.accent = (180, 0, 255)
        # Marco ampliado para que quepa mejor la leyenda de prioridades
        # Expandimos más: menos margen lateral y superior, más altura
        self.border_rect = pygame.Rect(
            60, 80, WINDOW_SIZE[0] - 120, WINDOW_SIZE[1] - 140)

    def run(self):# se mantiene true en el while (infinito)
        clock = pygame.time.Clock()
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return False
                elif event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        return True
                    if event.key == pygame.K_ESCAPE:
                        return False
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    # Clic en cualquier parte continúa
                    return True

            self.screen.fill(self.bg_color)

            # Título
            title = self.title_font.render("INSTRUCCIONES", True, self.accent)
            title_rect = title.get_rect(center=(WINDOW_SIZE[0] // 2, 70))
            self.screen.blit(title, title_rect)

            # Marco
            pygame.draw.rect(self.screen, self.accent, self.border_rect, 2)

            # Lista de controles mostradas en pantalla
            controles = [
                ("P", "Cancelar pedido"),
                ("O", "Recoger pedido"),
                ("I", "Inventario"),
                ("SPACE ->", "Retroceder"),
                ("FLECHAS o W/A/S/D ", "Moverse"),
                ("L" , "Guardar"),
                ("ESC", "Salir / Volver"),
            ]

            start_y = self.border_rect.top + 40
            line_h = 40
            key_color = (255, 255, 255)
            desc_color = (200, 200, 200)

            for i, (tecla, desc) in enumerate(controles):
                key_text = self.text_font.render(tecla, True, key_color)
                desc_text = self.small_font.render(desc, True, desc_color)
                key_x = self.border_rect.left + 60
                key_y = start_y + i * line_h
                self.screen.blit(key_text, (key_x, key_y))
                self.screen.blit(desc_text, (key_x +
                                             160, key_y +
                                             (key_text.get_height() -
                                              desc_text.get_height()) //
                                             2))

            # Leyenda de prioridades (solo Alta y Baja) en cascada, sin números
            legend_title = self.small_font.render(
                "PRIORIDAD DE PAQUETES", True, self.accent)
            legend_top = start_y + len(controles) * line_h + 14
            self.screen.blit(
                legend_title, (self.border_rect.left + 60, legend_top))

            square_size = 26
            base_x = self.border_rect.left + 70
            base_y = legend_top + 40
            prioridades = [
                ((120, 72, 0), "Alta"),
                ((0, 200, 180), "Baja")
            ]
            for i, (color, etiqueta) in enumerate(prioridades):
                rect = pygame.Rect(base_x,
                                   base_y + i * (square_size + 18),
                                   square_size,
                                   square_size)
                pygame.draw.rect(self.screen, color, rect, border_radius=3)
                pygame.draw.rect(self.screen, (255, 255, 255),
                                 rect, 2, border_radius=3)
                txt = self.small_font.render(etiqueta, True, (220, 220, 220))
                self.screen.blit(
                    txt, (rect.right + 14, rect.y + (square_size - txt.get_height()) // 2))

            # Hint recolocado casi al fondo del marco
            hint = self.small_font.render(
                "ENTER / SPACE / CLIC para continuar", True, (180, 180, 180))
            # Lo colocamos 10px por encima del borde inferior del rectángulo
            hint_rect = hint.get_rect(
                center=(
                    WINDOW_SIZE[0] // 2,
                    self.border_rect.bottom - 10))
            self.screen.blit(hint, hint_rect)

            pygame.display.flip()
            clock.tick(30)


class NameInputScreen: # pantalla que sale al ingresar nueva partida
    """Pantalla para ingresar el nombre del jugador (refactor desde main)."""

    def __init__(self, screen):
        #definicion de variables 
        self.screen = screen
        self.font_title = FONT_LARGE
        self.font_text = FONT_MEDIUM
        self.window = WINDOW_SIZE
        self.bg = (18, 18, 22)
        self.accent = (0, 200, 160)
        self.text_color = (230, 230, 230)
        self.buffer = ''

    def run(self): 
        clock = pygame.time.Clock()
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return None
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        return None
                    elif event.key == pygame.K_RETURN:
                        if self.buffer.strip():
                            return self.buffer.strip()
                    elif event.key == pygame.K_BACKSPACE:
                        self.buffer = self.buffer[:-1]
                    else:
                        ch = event.unicode
                        if ch.isprintable() and len(self.buffer) < 20:
                            self.buffer += ch
            self._draw()
            pygame.display.flip()
            clock.tick(60)

    def _draw(self): #muesta un espacio para que el jugador coloque su nombre
        self.screen.fill(self.bg)
        title = self.font_title.render("NOMBRE DEL JUGADOR", True, self.accent)
        self.screen.blit(
            title,
            title.get_rect(
                center=(
                    self.window[0] //
                    2,
                    120))) 
        prompt = self.font_text.render(
            "Escribe y ENTER para continuar", True, self.text_color)
        self.screen.blit(
            prompt,
            prompt.get_rect(
                center=(
                    self.window[0] //
                    2,
                    200)))
        box_w = 480
        pygame.draw.rect(
            self.screen,
            self.accent,
            (self.window[0] //
             2 -
             box_w //
             2,
             260,
             box_w,
             70),
            2,
            border_radius=8)
        texto = self.font_text.render(
            self.buffer or "_", True, (255, 255, 255))
        self.screen.blit(
            texto,
            texto.get_rect(
                center=(
                    self.window[0] //
                    2,
                    295)))
