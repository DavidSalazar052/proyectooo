from random import choice, choices, uniform
import requests
import json
import os


class Weather:  # base clima
    def __init__(self, data):
        if 'data' in data:
            data = data['data']
        self.city = data['city']
        self.initial = data['initial']
        self.conditions = data['conditions']
        self.transitions = data['transition']
        self.current = data["initial"]["condition"]  # siempre es clear
        self.intensity = data["initial"]["intensity"]  # Intensidad entre 0 y 1
        self.player = None
        # Variables para transición suave
        self.previous_state = self.current
        self.previous_intensity = self.intensity
        self.transition_time = 0  # Tiempo transcurrido en transición
        self.transition_duration = uniform(
            3.0, 5.0)  # Duración de 3-5 segundos
        self.in_transition = False

    def next_Stage(self):  # se realiza el cambio a el siguiente stage o fase
        probabilities = self.transitions.get(
            self.current, {})  # obtencion de las probabilidades
        weights = [
            probabilities.get(
                condition,
                0) for condition in self.conditions]  # consigue sus pesos
        if any(weights):
            # Guardar estado anterior para transición
            self.previous_state = self.current
            self.previous_intensity = self.intensity

            # Elegir nuevo estado
            self.current = choices(
                self.conditions, weights=weights, k=1
            )[0]
            self.intensity = uniform(0.0, 1.0)  # Nueva intensidad aleatoria

            # Iniciar transición suave
            self.in_transition = True
            self.transition_time = 0
            self.transition_duration = uniform(3.0, 5.0)

            print(
                f"Iniciando transición: {self.previous_state} → {self.current} (duración: {self.transition_duration:.1f}s)")
        return self.current

    # hace la transicion suave entre los climas
    def update_transition(self, delta_time):
        if self.in_transition:
            # hace la suma de la transicion con el tiempo restante
            self.transition_time += delta_time
            # si la trasicion del tiempo es mayor a la duracion entonces se
            # completo
            if self.transition_time >= self.transition_duration:
                # volvemos al valor de falso y se setea su transision como cero
                # para la siguiente
                self.in_transition = False
                self.transition_time = 0
                print(
                    f"Transición completada: {self.current} (intensidad: {self.intensity:.2f})")
            self.notify()  # se notifica al jugador los cambios

    # esta funcion es para el medio interpolado de el clima
    def get_interpolated_state(self):
        if not self.in_transition:  # si no hay transicion devuleve el mismo estado o clima
            return self.current, self.intensity

        # Calcular factor de interpolacion (0.0 = estado anterior, 1.0 = estado
        # nuevo)
        progress = self.transition_time / self.transition_duration
        # rangos de intensidad entre 0 y 1
        progress = min(1.0, max(0.0, progress))

        # Interpolación de intensidad
        interpolated_intensity = self.previous_intensity + \
            (self.intensity - self.previous_intensity) * progress

        # Para simplicidad, la condición cambia abruptamente a mitad de
        # transición
        if progress < 0.5:  # mientras el progreso sea menor a 0.5 usa el clima anterior para que el cambio no sea tan brusco se usa la mitad
            return self.previous_state, interpolated_intensity  # clima y intesidad anterior
        else:
            return self.current, interpolated_intensity  # clima e intensidad nueva

    def notify(self):  # aqui solo se notifica a el jugador como un observer para variar o modificar el movimiento
        state, intensity = self.get_interpolated_state()
        self.player.update(state, intensity)

    # ----- Serialización -----
    def to_dict(self):
        return {
            'city': self.city,
            'initial': self.initial,
            'conditions': self.conditions,
            'transition': self.transitions,
            'current': self.current,
            'intensity': self.intensity,
            'previous_state': self.previous_state,
            'previous_intensity': self.previous_intensity,
            'transition_time': self.transition_time,
            'transition_duration': self.transition_duration,
            'in_transition': self.in_transition
        }

    @classmethod
    def from_dict(cls, data):
        base = {
            'city': data.get('city', 'Unknown'),
            'initial': data.get('initial', {'condition': 'clear', 'intensity': 1.0}),
            'conditions': data.get('conditions', ['clear']),
            'transition': data.get('transition', {'clear': {'clear': 1.0}})
        }
        obj = cls(base)
        obj.current = data.get('current', obj.current)
        obj.intensity = data.get('intensity', obj.intensity)
        obj.previous_state = data.get('previous_state', obj.current)
        obj.previous_intensity = data.get('previous_intensity', obj.intensity)
        obj.transition_time = data.get('transition_time', 0)
        obj.transition_duration = data.get('transition_duration', obj.transition_duration)
        obj.in_transition = data.get('in_transition', False)
        return obj
