from data.data_manager import DataManager
from clases_base.factory import PedidoFactory
from clases_base.jugador import Jugador, MovimientoFlechas
from clases_base.mapa import Mapa


# setup de el data manager paa la implementacion y llamado en el main
def prepare_game_objects(loaded_state, nombre_jugador):
    dm = DataManager()
    mapa_data = dm.load_mapa()
    pedidos_data = dm.load_pedidos()
    clima_data = dm.load_clima()

    # Guardar en cache por si DataManager implementa side-effects
    dm.save_mapa(mapa_data)
    dm.save_pedidos(pedidos_data)
    dm.save_clima(clima_data)

    mapa = Mapa(mapa_data, clima_data)
    pedidos = [PedidoFactory.crear_pedido(p) for p in pedidos_data]
    estrategia = MovimientoFlechas()
    jugador = Jugador(40, 40, estrategia)
    mapa.weather.player = jugador
    loaded_full_context = None
    if loaded_state:
        try:
            if isinstance(loaded_state, dict) and loaded_state.get(
                    'type') == 'runtime_v2':
                rt = loaded_state['data']
                mapa = rt['mapa']
                jugador = rt['jugador']
                # Reconstruir jugador IA si viene en el runtime
                jugador_ia = rt.get('jugador_ia') if isinstance(rt, dict) else None
                # Paquetes que estaban en el mapa al guardar
                paquetes_mapa = rt.get('paquetes_mapa', [])
                # Reinsertar visualmente/logicamente en el mapa para que package_verification funcione
                try:
                    for p in paquetes_mapa:
                        if hasattr(mapa, 'package_insercion'):
                            mapa.package_insercion(p)
                except Exception:
                    pass
                # Inventario del jugador y de la IA (si existe) ya están en sus objetos
                paquetes_inv_j = list(getattr(jugador, 'paquetes', []) or [])
                paquetes_inv_ia = list(getattr(rt.get('jugador_ia', None), 'paquetes', []) or [])
                # Los del inventario no se dibujarán porque su tile ya no está marcado 'D',
                # pero sí deben estar en pedidos para que Game.time_out() los descuente.
                pedidos = paquetes_mapa + paquetes_inv_j + paquetes_inv_ia
                loaded_full_context = {
                    'tiempo_transcurrido': rt.get('tiempo_transcurrido', 0),
                    'tiempo_limite': rt.get('tiempo_limite', 900),
                    'pedidos_futuros': rt.get('paquetes_futuros', []),
                    # programación de spawn
                    'spawn_started': rt.get('spawn_started', True),
                    'spawn_last_elapsed': rt.get('spawn_last_elapsed', 0.0),
                    'spawn_interval': rt.get('spawn_interval', 60),
                }
                # asegurar enlace del weather al jugador tras reconstruccion
                try:
                    if hasattr(mapa, 'weather') and mapa.weather:
                        mapa.weather.player = jugador
                except Exception:
                    pass
            else:
                jugador = Jugador(loaded_state.x, loaded_state.y, estrategia)
                jugador.nombre_personaje = nombre_jugador or loaded_state.nombre
        except Exception as e:
            print(f"[WARN] Fallo aplicando estado cargado: {e}")
    else:
        if nombre_jugador:
            jugador.nombre_personaje = nombre_jugador
        # Si no se cargó jugador_ia, devolver None para que el caller cree uno por defecto
    try:
        jugador_ia  # noqa: F821
    except NameError:
        jugador_ia = None

    return mapa, jugador, pedidos, loaded_full_context, jugador_ia
