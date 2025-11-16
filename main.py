import pygame
from Game.game import Game
from Game.config import COLORS, FONT_SMALL, FONT_MEDIUM, FONT_LARGE, CELL_SIZE, PANEL_WIDTH, WINDOW_SIZE
from Game.screen import StartScreen, ResultScreen, InstructionsScreen, RankingScreen, LoadGameScreen, NameInputScreen
from clases_base.Jugador_Ia import Jugador_IA
from clases_base.Movimientos_IA import Dificultad_Facil , Dificultad_Media , Dificultad_Dificil
from data.game_setup import prepare_game_objects


def _assign_session_slot():
    try:
        from data.save_manager import SaveManager
        sm = SaveManager()
        return sm.choose_slot_for_quick_save()
    except Exception:
        return None


def _apply_loaded_runtime(game, loaded_full_context):
    if not loaded_full_context:
        return
    try:
        # restaurar tiempo transcurrido
        trans = int(loaded_full_context.get('tiempo_transcurrido', 0))
        delta_ms = trans * 1000
        game.stats.tiempo_inicio = pygame.time.get_ticks() - delta_ms  # fija base
        # restaurar limite si viene guardado
        limite = int(loaded_full_context.get('tiempo_limite', 900))
        try:
            game.jugador.puntaje.tiempo_m = limite
        except Exception:
            pass
        # restaurar cola de futuros
        game.paquetes_copy = loaded_full_context.get('pedidos_futuros', []).copy()
        # restaurar programación de spawn del siguiente paquete
        try:
            if 'spawn_interval' in loaded_full_context:
                game.spawn_interval = int(loaded_full_context.get('spawn_interval', 60))
        except Exception:
            pass
        try:
            # Si proviene de una carga, evitar el spawn inmediato
            game._started = bool(loaded_full_context.get('spawn_started', True))
        except Exception:
            game._started = True
        try:
            last_el = float(loaded_full_context.get('spawn_last_elapsed', game.get_total_elapsed()))
            game._last_paquete_spawn_elapsed = last_el
        except Exception:
            game._last_paquete_spawn_elapsed = game.get_total_elapsed()
    except Exception as e:
        print(f" No se pudo ajustar tiempo runtime: {e}")


def run_game_session():
    screen = pygame.display.set_mode(WINDOW_SIZE)
    pygame.display.set_caption("Courier Quest")

    loaded_state = None
    start_screen = None
    # Menú principal
    while True:
        start_screen = StartScreen(screen)
        action = start_screen.run()
        if action == 'exit':
            return None
        if action == 'ranking':
            RankingScreen(screen).run()
            continue
        if action == 'load_game':
            estado = LoadGameScreen(screen).run()
            if estado:
                loaded_state = estado
                action = 'new_game'
                break
            else:
                continue
        if action == 'new_game':
            break

    # Obtener la dificultad seleccionada del StartScreen
    dificultad = start_screen.get_difficulty() if start_screen else "facil"
    
    # Seleccionar la estrategia de IA según la dificultad-> AQUI SE VAN A COLOCAR LOS OTROS DOS MOVIMIENTOS DE LA IA 
    if dificultad == "facil":
        estrategia_ia = Dificultad_Facil()
    elif dificultad == "media":
        estrategia_ia = Dificultad_Media()
    elif dificultad == "dificil":
        estrategia_ia = Dificultad_Dificil()
    else:
        estrategia_ia = Dificultad_Facil()  # Por defecto

    # Nombre (solo partidas nuevas puras)
    nombre_jugador = None
    if not (isinstance(loaded_state, dict)
            and loaded_state.get('type') == 'runtime_v2'):
        nombre_jugador = NameInputScreen(screen).run()
        if nombre_jugador is None:
            return None

    # Instrucciones
    if not InstructionsScreen(screen).run():
        return None

    # Preparar objetos juego (puede devolver jugador_ia cargado)
    mapa, jugador, pedidos, loaded_full_context, loaded_jugador_ia = prepare_game_objects(
        loaded_state, nombre_jugador)
    fonts = {"small": FONT_SMALL, "medium": FONT_MEDIUM, "large": FONT_LARGE}

    if isinstance(loaded_state, dict) and loaded_state.get('type') == 'runtime_v2':
        assigned_slot = loaded_state.get('slot')  # reutiliza el slot cargado
    else:
        assigned_slot = _assign_session_slot()    # partida nueva: política automatica
    
    # Crear jugador IA: usar la instancia cargada si existe, sino crear nueva
    if isinstance(loaded_jugador_ia, dict) or loaded_jugador_ia is None:
        jugador_Ia = Jugador_IA(300, 300, estrategia_ia)
    else:
        jugador_Ia = loaded_jugador_ia
    
    game = Game(
        mapa,
        jugador,
        jugador_Ia,
        pedidos,
        COLORS,
        fonts,
        CELL_SIZE,
        PANEL_WIDTH,
        WINDOW_SIZE,
        assigned_slot=assigned_slot)

    if assigned_slot and hasattr(game.renderer, 'show_temp_message'):
        try:
            game.renderer.show_temp_message(
                f"Slot sesión: {assigned_slot}", 1500, 'top', 'small')
        except Exception:
            pass

    _apply_loaded_runtime(game, loaded_full_context)

    resultado = game.run()
    result_screen = ResultScreen(screen, resultado, game, jugador)
    accion = result_screen.run()
    return accion


def main():
    pygame.init()
    while True:
        accion = run_game_session()
        if accion is None or accion == 'quit':
            pygame.quit()
            return


if __name__ == "__main__":
    main()