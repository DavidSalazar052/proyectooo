
import requests
import json
import os
import pygame
from clases_base.factory import PedidoFactory
from clases_base.pedidos import Packet
from clases_base.clima import Weather


class Mapa:
    def __init__(self, data, clima_data=None):
        if 'data' in data:
            data = data['data']
        self.width = data['width']
        self.height = data['height']
        self.tiles = data['tiles']
        self.legend = data['legend']
        self.cityname = data.get('city_name', '')
        self.goal = data.get('goal', 0)
        self.maxtime = data.get('max_time', 0)

        # Usar los datos del clima pasados como parámetro
        if clima_data is not None:
            self.weather = Weather(clima_data)
        else:
            # Fallback por si no se pasan datos del clima
            self.weather = None
    def street_verification(self, x, y):
        # verificacion de las colisiones que daba error mejor dicho se caia
        if x < 0 or x >= self.width or y < 0 or y >= self.height:
            return False
        else:
            title = self.tiles[y][x]
            if title == 'C' or title == 'S' or title == 'P':
                return True
            elif title == 'B':
                return False
            return False

    def package_verification(self, x, y):
        #verifica si existe ese paquete en las coordenadas dadas
        if x < 0 or x >= self.width or y < 0 or y >= self.height:
            return False
        else:
            title = self.tiles[y][x]
            if title == 'D':
                return True
            return False

    # valores para la modificacion de velocidad segun el terreno
    def weight_surface(self, x, y):
        tile = self.tiles[y][x]
        return self.legend[tile].get('surface_weight', 1.0)

    def package_insercion(self, paquete):
        coordenadas_x = paquete.pickup[0]
        coordenadas_y = paquete.pickup[1]
        if self.street_verification(coordenadas_x, coordenadas_y) == False:
            # verifica si el paquete se puede insertar en el mapa y pone una D
            self.tiles[coordenadas_y][coordenadas_x] = 'D'

    def get_weather(self):
        self.weather.next_Stage()
        gasto_clima = 0
        intensity_factor = getattr(self, 'climate_intensity', 1.0)
        if self.stage == 'clear':
                gasto_clima = 0
                return gasto_clima
        elif self.stage == 'clouds':
                gasto_clima = 0.05 * intensity_factor
                return gasto_clima
        elif self.stage == 'rain_light':
                gasto_clima = 0.1 * intensity_factor
                return gasto_clima
        elif self.stage == 'rain':
                gasto_clima = 0.15 * intensity_factor
                return gasto_clima
        elif self.stage == 'storm':
                gasto_clima = 0.3 * intensity_factor
                return gasto_clima
        elif self.stage == 'fog':
                gasto_clima = 0.08 * intensity_factor
                return gasto_clima
        elif self.stage == 'wind':
                gasto_clima = 0.1 * intensity_factor
                return gasto_clima
        elif self.stage == 'heat':
                gasto_clima = 0.2 * intensity_factor
                return gasto_clima
        elif self.stage == 'cold':
                gasto_clima = 0.12 * intensity_factor
                return gasto_clima
        elif self.stage is None:
                pass
        
    # ----- Serialización -----
    def to_dict(self):
        return {
            'width': self.width,
            'height': self.height,
            'tiles': self.tiles,
            'legend': self.legend,
            'city_name': self.cityname,
            'goal': self.goal,
            'max_time': self.maxtime,
            'weather': self.weather.to_dict() if self.weather else None
        }

    @classmethod
    def from_dict(cls, data):
        clima = data.get('weather')
        if clima:
            from clases_base.clima import Weather  # evitar ciclo
            clima_obj = Weather.from_dict(clima)
        else:
            clima_obj = None
        base = {
            'width': data.get('width', 0),
            'height': data.get('height', 0),
            'tiles': data.get('tiles', []),
            'legend': data.get('legend', {}),
            'city_name': data.get('city_name', ''),
            'goal': data.get('goal', 0),
            'max_time': data.get('max_time', 0),
        }
        obj = cls(base, clima_obj.to_dict() if clima_obj else None)
        if clima_obj:
            obj.weather = clima_obj
        return obj
