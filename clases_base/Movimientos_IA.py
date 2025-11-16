from abc import ABC, abstractmethod

class MovimientoStrategy_IA(ABC):  # movimientos o esrategia de movimientos
    @abstractmethod
    def mover(
            self,
            jugador,
            lista_Paquetes,
            mapa=None,
            tiempo_actual=0):   
        pass


import random
from queue import Queue
import time

import random
from queue import Queue
import time

class Dificultad_Facil(MovimientoStrategy_IA):
    def __init__(self):
        # Cola FIFO de paquetes actualmente en el mapa
        self.cola_paquetes = Queue()
        self.objetivo_actual = None
        self.ultimo_cambio_objetivo = time.time()

    def mover(self, jugador, lista_Paquetes, mapa=None, tiempo_actual=0):
        cell_size = 20  # tamaño de cada celda en el mapa

        # ---  Actualizar la cola con los paquetes que existen en el mapa ---
        # Solo encolamos los que estan realmente en el mapa (segun package_verification)
        paquetes = lista_Paquetes.copy()
        random.shuffle(paquetes)  # mezclar para variar el orden de insercion

        #Esta verificacion lo que permite que la IA detecte en el mapa si existen o si la IA posee paquetes en su inventario
        # de no ser alguno de los dos casos anteriores la IA para y recuperara energia para que no se mueva sin sentido y gaste
        # energia innecesaria para la jugabilidad. 
        for paquete in paquetes:
            if mapa.package_verification(paquete.pickup[0], paquete.pickup[1]):
                if paquete not in list(self.cola_paquetes.queue):
                    self.cola_paquetes.put(paquete)

        # ---  Elegir objetivo actual (si hay paquetes disponibles) ---
        if (self.objetivo_actual is None or
            random.random() < 0.1 or  # 10% probabilidad de cambiar objetivo
            time.time() - self.ultimo_cambio_objetivo > 10):
            
            if not self.cola_paquetes.empty():
                self.objetivo_actual = self.cola_paquetes.get()
                self.ultimo_cambio_objetivo = time.time()
            else:
                self.objetivo_actual = None

        
        # ---  Si no hay objetivo ni paquetes, no moverse ---
        if self.objetivo_actual is None and self.cola_paquetes.empty() and not jugador.tiene_paquete():
            # IA sin trabajo → no hace nada este turno
            return
            

        # --- 4️⃣ Movimiento aleatorio basico (Random Walk) ---
        while True:  # simula un do-while
            direccion = random.randint(0, 3)  # 0: arriba, 1: abajo, 2: izq, 3: der
            nueva_x, nueva_y = jugador.x, jugador.y

            if direccion == 0:
                nueva_y -= jugador.vel
                jugador.set_Sprites("up")
            elif direccion == 1:
                nueva_y += jugador.vel
                jugador.set_Sprites("down")
            elif direccion == 2:
                nueva_x -= jugador.vel
                jugador.set_Sprites("left")
            else:
                nueva_x += jugador.vel
                jugador.set_Sprites("right")

            # --- Verificacion con el mapa ---
            if mapa:
                grid_x = int(nueva_x // cell_size)
                grid_y = int(nueva_y // cell_size)

                # Verifica limites del mapa
                if 0 <= grid_x < mapa.width and 0 <= grid_y < mapa.height:
                    # Si la celda es calle, avanza
                    if mapa.street_verification(grid_x, grid_y):
                        jugador.x, jugador.y = nueva_x, nueva_y
                        break
                    else:
                        # Si no es calle → intenta entregar o recoger paquete
                        jugador.intentar_entregar_paquete(mapa)
                        jugador.intentar_recoger_paquete(mapa, lista_Paquetes)
                        # vuelve a intentar moverse
            else:
                # Si no hay mapa, simplemente se mueve
                jugador.x, jugador.y = nueva_x, nueva_y
                break

        # --- Ocasionalmente encola nuevos paquetes del mapa ---
        if random.random() < 0.05 and lista_Paquetes:
            for paquete in lista_Paquetes:
                gx, gy = int(paquete.x // cell_size), int(paquete.y // cell_size)
                if mapa.package_verification(gx, gy):
                    self.cola_paquetes.put(paquete)



class Dificultad_Media(MovimientoStrategy_IA):
    def __init__(self, alpha=1.0, beta=1.0, gamma=20.0, depth=2):
            self.alpha = float(alpha) # peso de la recompensa esperada
            self.beta = float(beta) #peso de la distancia al objetivo
            self.gamma = float(gamma) # peso de la penalización por clima
            self.depth = max(1, int(depth)) # profundidad dentro del arbol minimax

    def mover(self, jugador, lista_Paquetes, mapa=None, tiempo_actual=0): # funcion para el movimiento de la IA
            import heapq, random
            cell_size = 20 # tamano de la celda del mapa 

            vel_fn = getattr(jugador, 'get_velocidad_actual', None) # obtener velacidad actual
            vel = vel_fn() if callable(vel_fn) else getattr(jugador, 'vel', 5) # se realiza un valor con defecto de 5
            if vel <= 0:
                return
            
            
        #Esta verificacion lo que permite que la IA detecte en el mapa si existen o si la IA posee paquetes en su inventario
        # de no ser alguno de los dos casos anteriores la IA para y recuperara energia para que no se mueva sin sentido y gaste
        # energia innecesaria para la jugabilidad. 
            paquetes = []
            for paquete in lista_Paquetes: 
               if mapa.package_verification(paquete.pickup[0], paquete.pickup[1]): # verifica si el paquete se encuentra en el mapa
                   if paquete not in paquetes: # si el paquete no se encuentra en la lista de paquetes 
                       paquetes.append(paquete) # se agrega el pauete dentro de la lista

            if not paquetes and not jugador.tiene_paquete(): # si no hay paquetes en el mapa y no la IA no tiene paquete no realiza movimientos 
                return # y recarga su energia hasta 100

            # ---------------- utilidades ----------------
            def is_trav(gx, gy): # verificacion de la celda si es transitable
                if not mapa:
                    return True
                if gx < 0 or gy < 0 or gx >= mapa.width or gy >= mapa.height: # verifica los limites del mapa
                    return False
                try:
                    return mapa.street_verification(gx, gy) or mapa.package_verification(gx, gy) # verifica si es calle o paquete
                except Exception:
                    return mapa.street_verification(gx, gy) # en caso de error solo verifica si es calle

            def grid_from_pxpy(px, py):
                return int(px // cell_size), int(py // cell_size) # convierte de pixeles a coordenadas de la grilla

            def nearest_traversable_to(goal_g, max_radius=4): # busca la celda transitable mas cercana al objetivo 
                gx, gy = goal_g
                if is_trav(gx, gy): # verifica si la celda objetivo es transitable 
                    return goal_g
                best = None 
                best_d = 10**9
                for r in range(1, max_radius + 1): # radio de busqueda para celda transitable mas cercana 
                    for dx in range(-r, r + 1): 
                        for dy in range(-r, r + 1):
                            x, y = gx + dx, gy + dy
                            if is_trav(x, y): # verifica si la celda si es transitable 
                                d = abs(dx) + abs(dy)  # distancia manhattan
                                if d < best_d: # si la distancia es menor a la mejor distancia encontrada
                                    best_d = d  # actualiza la mejor distancia
                                    best = (x, y)
                    if best is not None:
                        break
                return best

            def astar_path_len(start_g, goal_g, max_exp=2000): # algoritmo A* para encontrar la longitud del camino 
                if start_g == goal_g:
                    return 0
                def h(a, b):
                    return abs(a[0] - b[0]) + abs(a[1] - b[1])
                open_h = []
                heapq.heappush(open_h, (h(start_g, goal_g), 0, start_g))
                g_score = {start_g: 0}
                closed = set()
                exp = 0
                while open_h and exp < max_exp:
                    f, g, node = heapq.heappop(open_h)
                    if node in closed:
                        continue
                    if node == goal_g:
                        return g
                    closed.add(node)
                    nx, ny = node
                    for dx, dy in ((1,0),(-1,0),(0,1),(0,-1)):
                        vx, vy = nx + dx, ny + dy
                        if not is_trav(vx, vy):
                            continue
                        ng = g + 1
                        if ng < g_score.get((vx, vy), 10**9):
                            g_score[(vx, vy)] = ng
                            heapq.heappush(open_h, (ng + h((vx, vy), goal_g), ng, (vx, vy)))
                    exp += 1
                return None

            def weather_penalty(jug):
                stage = getattr(jug, 'stage', None)
                intensity = float(getattr(jug, 'climate_intensity', 1.0))
                return intensity if stage and stage != 'clear' else 0.0

            def evaluate(px, py, carrying, package_available=True):
                # Si está llevando paquete, evalúa hacia su dropoff
                if carrying and getattr(jugador, 'paquetes', None) and len(jugador.paquetes) > 0:
                    p = jugador.paquetes[0]
                    expected = float(getattr(p, 'payout', 0.0))
                    start = grid_from_pxpy(px, py)
                    goal_raw = p.dropoff
                    goal = nearest_traversable_to(goal_raw) or goal_raw
                    plen = astar_path_len(start, goal)
                    dist_cells = float(plen) if plen is not None else 9999.0
                else:
                    # escoger el mejor pickup disponible (si package_available True) o el segundo mejor si False
                    picks = []
                    cx, cy = grid_from_pxpy(px, py)
                    for p in lista_Paquetes:
                        try:
                            if mapa and not mapa.package_verification(p.pickup[0], p.pickup[1]):
                                continue
                        except Exception:
                            continue
                        d = abs(cx - p.pickup[0]) + abs(cy - p.pickup[1])
                        picks.append((d, p))
                    if not picks:
                        return 0.0
                    picks.sort(key=lambda t: t[0])
                    target = picks[0][1] if package_available else (picks[1][1] if len(picks) > 1 else picks[0][1])
                    expected = float(getattr(target, 'payout', 0.0))
                    start = grid_from_pxpy(px, py)
                    goal_raw = target.pickup
                    goal = nearest_traversable_to(goal_raw) or goal_raw
                    plen = astar_path_len(start, goal)
                    dist_cells = float(plen) if plen is not None else 9999.0
                wpen = weather_penalty(jugador)
                return (self.alpha * expected) - (self.beta * dist_cells) - (self.gamma * wpen)

            # ---------------- Minimax ----------------
            moves = [(0, -vel, 'up'), (0, vel, 'down'), (-vel, 0, 'left'), (vel, 0, 'right')]
            NEG_INF = -1e9
            memo = {}

            def minimax(px, py, carrying, depth, maximizing, package_available=True):
                key = (int(px), int(py), bool(carrying), int(depth), bool(maximizing), bool(package_available))
                if key in memo:
                    return memo[key]
                if depth == 0:
                    val = evaluate(px, py, carrying, package_available)
                    memo[key] = val
                    return val

                if maximizing:
                    best = NEG_INF
                    for dx, dy, _ in moves:
                        nx, ny = px + dx, py + dy
                        gx, gy = grid_from_pxpy(nx, ny)
                        if not is_trav(gx, gy):
                            continue
                        # si entrega al llegar al dropoff, cambiar carrying
                        new_carry = carrying
                        if carrying and getattr(jugador, 'paquetes', None) and len(jugador.paquetes) > 0:
                            drop = jugador.paquetes[0].dropoff
                            if (gx, gy) == tuple(drop):
                                new_carry = False
                        v = minimax(nx, ny, new_carry, depth - 1, False, package_available)
                        if v > best:
                            best = v
                    memo[key] = best if best != NEG_INF else evaluate(px, py, carrying, package_available)
                    return memo[key]
                else:
                    # nodo MIN: adversario intenta quitar el mejor paquete; modelamos como elegir disponibilidad
                    # entre package_available True/False; el adversario escogerá el peor para nosotros (min).
                    v_true = minimax(px, py, carrying, depth - 1, True, True)
                    v_false = minimax(px, py, carrying, depth - 1, True, False)
                    val = min(v_true, v_false)
                    memo[key] = val
                    return val

            # elegir mejor movimiento del primer paso
            candidates = []
            for dx, dy, sprite in moves:
                nx, ny = jugador.x + dx, jugador.y + dy
                gx, gy = grid_from_pxpy(nx, ny)
                if not is_trav(gx, gy):
                    continue
                carrying = bool(getattr(jugador, 'paquetes', None) and len(jugador.paquetes) > 0)
                score = minimax(nx, ny, carrying, self.depth - 1, False, True)
                score += random.uniform(-0.01, 0.01)
                candidates.append((score, (dx, dy, sprite), nx, ny))

            if not candidates:
                return
            candidates.sort(key=lambda t: t[0], reverse=True)
            best = candidates[0]
            _, (dx, dy, sprite), nx, ny = best

            if mapa:
                gx, gy = grid_from_pxpy(nx, ny)
                if is_trav(gx, gy):
                    jugador.x, jugador.y = nx, ny
                    jugador.set_Sprites(sprite)
                else:
                    try:
                        jugador.intentar_entregar_paquete(mapa)
                        jugador.intentar_recoger_paquete(mapa, lista_Paquetes, tiempo_actual)
                    except Exception:
                        pass
                    return
            else:
                jugador.x, jugador.y = nx, ny
                jugador.set_Sprites(sprite)

            try:
                jugador.intentar_entregar_paquete(mapa)
                jugador.intentar_recoger_paquete(mapa, lista_Paquetes, tiempo_actual)
            except Exception:
                pass
        # fin de mover (Minimax)


class Dificultad_Dificil(MovimientoStrategy_IA):
    def __init__(self,
                 alpha=1.2,
                 beta=1.0,
                 gamma=0.5,
                 delta=0.4,
                 climathresh=0.0,
                 fatigue_threshold=30,
                 max_expansion=4000,
                 cache_paths=True):
        self.alpha = float(alpha)
        self.beta = float(beta)
        self.gamma = float(gamma)
        self.delta = float(delta)
        self.climathresh = float(climathresh)
        self.fatigue_threshold = int(fatigue_threshold)
        self.max_expansion = int(max_expansion)
        self.cache_paths = bool(cache_paths)
        self._path_cache = {}
        self._current_path = []  # lista de celdas (grid) pendientes
        self._last_climate_signature = None
        self._target_package = None  # paquete objetivo actual (para verificar desaparición)

    # --------------- Utilidades básicas ---------------
    def _cell_size(self):
        return 20  # mantener coherente con otras estrategias

    def _grid(self, px, py):
        cs = self._cell_size()
        return int(px // cs), int(py // cs)

    def _is_traversable(self, mapa, gx, gy):
        if not mapa:
            return True
        if gx < 0 or gy < 0 or gx >= mapa.width or gy >= mapa.height:
            return False
        try:
            return mapa.street_verification(gx, gy) or mapa.package_verification(gx, gy)
        except Exception:
            return mapa.street_verification(gx, gy)

    def _nearest_traversable(self, mapa, goal_g, max_radius=5):
        gx, gy = goal_g
        if self._is_traversable(mapa, gx, gy):
            return goal_g
        best = None
        best_d = 10**9
        for r in range(1, max_radius + 1):
            for dx in range(-r, r + 1):
                for dy in range(-r, r + 1):
                    x, y = gx + dx, gy + dy
                    if self._is_traversable(mapa, x, y):
                        d = abs(dx) + abs(dy)
                        if d < best_d:
                            best_d = d
                            best = (x, y)
            if best is not None:
                break
        return best

    def _edge_cost(self, jugador, mapa, from_cell, to_cell):
        # Coste base por moverse 1 celda
        base = 1.0
        if mapa:
            fx, fy = to_cell
            try:
                base *= mapa.weight_surface(fx, fy)
            except Exception:
                pass
        # Penalización por clima adverso
        stage = getattr(jugador, 'stage', None)
        intensity = float(getattr(jugador, 'climate_intensity', 1.0))
        if stage and stage != 'clear' and intensity > self.climathresh:
            base += self.gamma * intensity
        # Penalización por fatiga (resistencia baja)
        resistencia = float(getattr(jugador, 'resistencia', 100.0))
        if resistencia < self.fatigue_threshold:
            # mientras menor la resistencia más se incrementa el coste
            factor = (self.fatigue_threshold - resistencia) / max(self.fatigue_threshold, 1)
            base += self.delta * factor
        return base

    def _heuristic(self, a, b):
        # Manhattan como heurística admisible (costes >=1)
        return abs(a[0] - b[0]) + abs(a[1] - b[1])

    def _a_star(self, jugador, mapa, start, goal):
        if start == goal:
            return 0.0, [start]
        # Firma para cache
        if self.cache_paths:
            stage = getattr(jugador, 'stage', None)
            intensity = float(getattr(jugador, 'climate_intensity', 1.0))
            cache_key = (start, goal, stage, round(intensity, 2))
            if cache_key in self._path_cache:
                return self._path_cache[cache_key]

        import heapq
        open_h = []
        heapq.heappush(open_h, (self._heuristic(start, goal), 0.0, start, None))
        came_from = {}
        g_score = {start: 0.0}
        expansions = 0
        max_exp = self.max_expansion
        while open_h and expansions < max_exp:
            f, g, node, prev = heapq.heappop(open_h)
            if node in came_from:  # ya procesado
                continue
            came_from[node] = prev
            if node == goal:
                # reconstruir camino
                path = []
                cur = node
                while cur is not None:
                    path.append(cur)
                    cur = came_from[cur]
                path.reverse()
                res = (g, path)
                if self.cache_paths:
                    self._path_cache[cache_key] = res
                return res
            x, y = node
            for dx, dy in ((1,0),(-1,0),(0,1),(0,-1)):
                nx, ny = x + dx, y + dy
                if not self._is_traversable(mapa, nx, ny):
                    continue
                nc = g + self._edge_cost(jugador, mapa, (x, y), (nx, ny))
                if nc < g_score.get((nx, ny), 1e18):
                    g_score[(nx, ny)] = nc
                    heapq.heappush(open_h, (nc + self._heuristic((nx, ny), goal), nc, (nx, ny), node))
            expansions += 1
        return None, None

    # --------------- Selección de objetivo ---------------
    def _choose_package(self, jugador, lista_Paquetes, mapa, start_cell):
        candidates = []
        stage = getattr(jugador, 'stage', None)
        intensity = float(getattr(jugador, 'climate_intensity', 1.0))
        clima_pen = (intensity if stage and stage != 'clear' else 0.0) * self.gamma
        resistencia = float(getattr(jugador, 'resistencia', 100.0))
        fatigue_pen = (max(0.0, self.fatigue_threshold - resistencia) / max(self.fatigue_threshold,1)) * self.delta

        for p in lista_Paquetes:
            try:
                if mapa and not mapa.package_verification(p.pickup[0], p.pickup[1]):
                    continue
            except Exception:
                continue
            pickup_raw = tuple(p.pickup)
            drop_raw = tuple(p.dropoff)
            # ajustar a celdas transitables cercanas
            pickup = self._nearest_traversable(mapa, pickup_raw) or pickup_raw
            drop = self._nearest_traversable(mapa, drop_raw) or drop_raw
            c1, path1 = self._a_star(jugador, mapa, start_cell, pickup)
            if path1 is None:
                continue
            c2, path2 = self._a_star(jugador, mapa, pickup, drop)
            if path2 is None:
                continue
            payout = float(getattr(p, 'payout', 0.0))
            total_cost = (c1 + c2)
            score = self.alpha * payout - self.beta * total_cost - clima_pen - fatigue_pen
            candidates.append((score, p, path1, path2))

        if not candidates:
            return None, None, None
        candidates.sort(key=lambda t: t[0], reverse=True)
        _, psel, path_to_pick, path_to_drop = candidates[0]
        # Unir rutas: ya estamos en start -> pickup (path1) luego pickup->drop (path2)
        full = path_to_pick[1:] + path_to_drop[1:]  # evitar repetir pickup dos veces
        return psel, full, path_to_drop

    # --------------- Movimiento siguiendo path ---------------
    def _advance_along_path(self, jugador):
        if not self._current_path:
            return False
        cs = self._cell_size()
        target_cell = self._current_path[0]
        gx, gy = target_cell
        # Convertir celda a posición en píxeles (centrar en celda)
        target_px = gx * cs + cs // 2
        target_py = gy * cs + cs // 2
        # Mover en eje x/y hacia target
        moved = False
        # velocidad efectiva
        vel_fn = getattr(jugador, 'get_velocidad_actual', None)
        vstep = vel_fn() if callable(vel_fn) else getattr(jugador, 'vel', cs)
        vstep = max(0, int(vstep)) or 1
        if abs(jugador.x - target_px) > 0:
            if jugador.x < target_px:
                jugador.x += min(vstep, target_px - jugador.x)
                jugador.set_Sprites('right')
            else:
                jugador.x -= min(vstep, jugador.x - target_px)
                jugador.set_Sprites('left')
            moved = True
        elif abs(jugador.y - target_py) > 0:
            if jugador.y < target_py:
                jugador.y += min(vstep, target_py - jugador.y)
                jugador.set_Sprites('down')
            else:
                jugador.y -= min(vstep, jugador.y - target_py)
                jugador.set_Sprites('up')
            moved = True
        # Si llegó a la celda objetivo, retirar de la ruta
        if abs(jugador.x - target_px) <= 1 and abs(jugador.y - target_py) <= 1:
            self._current_path.pop(0)
        return moved

    # --------------- Método principal ---------------
    def mover(self, jugador, lista_Paquetes, mapa=None, tiempo_actual=0):
        # Verificar movilidad por velocidad y resistencia
        vel_fn = getattr(jugador, 'get_velocidad_actual', None)
        vel = vel_fn() if callable(vel_fn) else getattr(jugador, 'vel', 5)
        if vel <= 0:
            return
        if hasattr(jugador, 'puede_moverse') and not jugador.puede_moverse():
            # Recuperación pasiva
            if hasattr(jugador, 'actualizar_resistencia'):
                jugador.actualizar_resistencia(False)
            return

        cs = self._cell_size()
        carrying = bool(getattr(jugador, 'paquetes', None) and len(jugador.paquetes) > 0)
        start_cell = self._grid(jugador.x, jugador.y)

        # Verificación tipo "media": si el paquete objetivo desapareció, detenerse abruptamente.
        if not carrying and self._target_package is not None:
            try:
                gx, gy = int(self._target_package.pickup[0]), int(self._target_package.pickup[1])
                disponible = bool(mapa and mapa.package_verification(gx, gy))
            except Exception:
                disponible = False
            if not disponible:
                # Otro jugador lo tomó: abortar ruta y no moverse este tick
                self._current_path = []
                self._target_package = None
                return
            # Si estamos exactamente en el pickup, intentar recoger y terminar el tick
            if start_cell == (gx, gy):
                try:
                    jugador.intentar_recoger_paquete(mapa, lista_Paquetes, tiempo_actual)
                except Exception:
                    pass
                return

        # Firma clima para decidir replanificación
        climate_sig = (getattr(jugador, 'stage', None), round(float(getattr(jugador, 'climate_intensity', 1.0)),2))

        # Condiciones para recalcular ruta:
        need_replan = False
        if climate_sig != self._last_climate_signature:
            need_replan = True
        if not self._current_path:
            need_replan = True
        if carrying and self._current_path:
            # Verificar que el destino final corresponda al dropoff actual
            drop = tuple(jugador.paquetes[0].dropoff)
            if self._current_path and self._current_path[-1] != drop:
                need_replan = True

        if need_replan:
            self._last_climate_signature = climate_sig
            self._current_path = []
            if carrying:
                # Planificar hacia el dropoff del primer paquete
                drop_raw = tuple(jugador.paquetes[0].dropoff)
                drop = self._nearest_traversable(mapa, drop_raw) or drop_raw
                cost, path = self._a_star(jugador, mapa, start_cell, drop)
                if path:
                    self._current_path = path[1:]  # ya está en start_cell
                # Al llevar paquete, no hay paquete objetivo de pickup
                self._target_package = None
            else:
                # Elegir paquete objetivo
                paquete_sel, full_path, _ = self._choose_package(jugador, lista_Paquetes, mapa, start_cell)
                if paquete_sel and full_path:
                    self._current_path = full_path
                    self._target_package = paquete_sel
                else:
                    self._target_package = None

        # Avanzar un paso hacia el siguiente objetivo
        moved = self._advance_along_path(jugador)

        # Interacciones de paquete (recoger / entregar) tras moverse
        try:
            jugador.intentar_entregar_paquete(mapa)
            jugador.intentar_recoger_paquete(mapa, lista_Paquetes, tiempo_actual)
        except Exception:
            pass

        # Si recogió un paquete, limpiar objetivo de pickup
        if not carrying and (getattr(jugador, 'paquetes', None) and len(jugador.paquetes) > 0):
            self._target_package = None

        # Actualizar resistencia según movimiento
        if hasattr(jugador, 'actualizar_resistencia'):
            jugador.actualizar_resistencia(bool(moved))

        # Si ruta consumida y aún no lleva paquete, intentar nueva selección rápida
        if not self._current_path and not carrying:
            paquete_sel, full_path, _ = self._choose_package(jugador, lista_Paquetes, mapa, self._grid(jugador.x, jugador.y))
            if paquete_sel and full_path:
                self._current_path = full_path

        # fin mover difícil




