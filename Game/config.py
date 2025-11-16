import pygame

# --- Tamaños de celdas y mapa ---
CELL_SIZE = 20
MAP_WIDTH = 30 * CELL_SIZE
MAP_HEIGHT = 30 * CELL_SIZE
# Eliminamos panel lateral: ancho 0 para que el mapa ocupe toda la ventana
PANEL_WIDTH = 0

# La ventana ahora es exactamente del tamaño del mapa
WINDOW_SIZE = (MAP_WIDTH, MAP_HEIGHT)

# --- Fuentes ---
pygame.font.init()
FONT_SMALL = pygame.font.Font(None, 18)
FONT_MEDIUM = pygame.font.Font(None, 22)
FONT_LARGE = pygame.font.Font(None, 28)

# --- Colores ---
COLORS = {
    'C': (100, 100, 100),       # Calle - gris
    'S': (255, 255, 100),       # Semáforo - amarillo claro
    'P': (100, 255, 100),       # Plaza - verde claro
    'B': (127, 255, 212),       # Edificio - turquesa
    'D': (255, 0, 255),         # Paquete - magenta
    'background': (30, 30, 30),  # Fondo
    'panel_bg': (50, 50, 50),   # Panel lateral
    'Dropoff': (40, 150, 250),  # Área de entrega
    'text': (255, 255, 255),    # Blanco
    'text_yellow': (255, 255, 0),
    'text_green': (0, 255, 0),
    'text_red': (255, 100, 100),
    'border': (100, 100, 100)
}
