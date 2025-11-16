import os
import pygame
import json
from datetime import datetime, timezone


class Packet:
    def __init__(
            self,
            id,
            pickup,
            dropoff,
            payout,
            deadline,
            weight,
            priority,
            release_time):
        self.id = id
        self.pickup = pickup
        self.dropoff = dropoff
        self.payout = payout
        self.deadline = deadline
        self.weight = weight
        self.priority = priority
        self.release_time = release_time
        self.division = 0
        # Calcula tiempo al crear el objeto
        self.tiempo = self.obtener_deadline_reducido()
        self.contador = self.tiempo

        # Cargar sprites
        ruta_imagenes = os.path.join("images")
        self.sprites = {
            "dropoff": pygame.transform.scale(
                pygame.image.load(os.path.join(
                    ruta_imagenes, "paquete_dropout.png")),
                (30, 30)
            ),
            "pickup": pygame.transform.scale(
                pygame.image.load(os.path.join(
                    ruta_imagenes, "paquete_pickup.png")),
                (30, 30)
            ),
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            id=data['id'],
            pickup=data['pickup'],
            dropoff=data['dropoff'],
            payout=data['payout'],
            deadline=data['deadline'],
            weight=data['weight'],
            priority=data['priority'],
            release_time=data['release_time']
        )

    def __lt__(self, otra):  # segemento que permite que funcione como cola de prioridad
        if self.priority == otra.priority:
            return self.deadline < otra.deadline
        return self.priority < otra.priority

    def to_dict(self):
        return {
            'id': self.id,
            'pickup': self.pickup,
            'dropoff': self.dropoff,
            'payout': self.payout,
            'deadline': self.deadline,
            'weight': self.weight,
            'priority': self.priority,
            'release_time': self.release_time,
            'tiempo': getattr(self, 'tiempo', 0),
            'contador': getattr(self, 'contador', 0),
            'tiempo_recogida': getattr(self, 'tiempo_recogida', None)
        }

    @classmethod
    def from_dict(cls, data):
        obj = cls(
            id=data['id'],
            pickup=tuple(data['pickup']),
            dropoff=tuple(data['dropoff']),
            payout=data['payout'],
            deadline=data['deadline'],
            weight=data['weight'],
            priority=data['priority'],
            release_time=data.get('release_time', 0)
        )
        obj.tiempo = data.get('tiempo', obj.obtener_deadline_reducido())
        obj.contador = data.get('contador', obj.tiempo)
        obj.tiempo_recogida = data.get('tiempo_recogida')
        return obj

    from datetime import datetime, timezone

    # obtencion de deadline para la verificacion del contador del paquete
    def obtener_deadline_reducido(self):
        time_part = str(
            self.deadline).split("T")[1].replace(
            "Z", "")  # "12:10"
        dt = datetime.strptime(time_part, "%H:%M")
        minutos = dt.hour * 60 + dt.minute
        return minutos // self.get_Porcentaje_Reducido(minutos * 60)

    def get_Porcentaje_Reducido(self, deadline_seconds):
        """ reduccion de los deadline del paquete con el mapa debido a que algunos alcanzaban mas de 11 minutos si comparabamos hora """
        # Ajusta los rangos de mayor a menor
        if deadline_seconds >= 720:
            return 5
        elif deadline_seconds >= 660:
            return 4
        elif deadline_seconds >= 600:
            return 4
        elif deadline_seconds >= 540:
            return 4
        elif deadline_seconds >= 480:
            return 4
        else:
            return 1

    def reducir_conteo(self):  # Disminuye el contador cada segundo
        self.contador -= 1

    def resetear_conteo(self):  # Reinicia el contador al valor inicial
        self.contador = self.tiempo
