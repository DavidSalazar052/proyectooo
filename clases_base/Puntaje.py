from clases_base.Reputacion import Reputacion


class puntaje:
    def __init__(self, reputacion=None):
        self.tiempo_m = 900
        self.score_final = 0
        self.reputacion = reputacion

    def score_base(self):  # score base solicitado en el enunciado
        return self.reputacion.suma_pagos * self.reputacion.multiplicador_pago()

    def registrar_cancelacion(self):  # se registra una cancelacion
        self.reputacion.cancelar_pedido()

    def score(self, tiempo_actual):  # score final que se obtiene al perder o ganar el game
        self.score_final = self.score_base() - self.penalizaciones() + \
            self.calcular_bonus_tiempo(tiempo_actual)
        return float(self.score_final)

    def penalizaciones(self):  # penalizaciones en base a su reputacion
        porcentaje = 0.05  # 5% de lo ganado por cada cancelacion pusismos 5 dado que no se muestra cuanto porcentaje ha de ser
        return self.reputacion.penalizaciones * \
            (self.reputacion.suma_pagos * porcentaje)

    def calcular_bonus_tiempo(self, tiempo_actual):  # calcula el bonus de timepo
        tiempo_restante = self.tiempo_m - tiempo_actual
        porcentaje_restante = tiempo_restante / self.tiempo_m

        if porcentaje_restante >= 0.20:  # si es un porcentaje de 20 o mas
            return self.reputacion.suma_pagos * 0.10  # 10 de bonus
        return 0

    def tiene_victoria(self):  # condicion de victoria
        return self.reputacion.suma_pagos >= 5000 and not self.reputacion.game_over()

    def tiene_derrota(self):  # condicion de derrota
        return self.reputacion.game_over()




    # ----- Serializacion -----
    def to_dict(self):
        return {
            'tiempo_m': self.tiempo_m,
            'score_final': self.score_final,
            'cancelaciones': getattr(self, 'cancelaciones', 0),
            'entregas_tempranas': getattr(self, 'entregas_tempranas', 0),
            'entregas_a_tiempo': getattr(self, 'entregas_a_tiempo', 0)
        }

    @classmethod
    def from_dict(cls, data, reputacion: Reputacion):
        obj = cls(reputacion)
        obj.tiempo_m = data.get('tiempo_m', 900)
        obj.score_final = data.get('score_final', 0)
        # probar 
        return obj
