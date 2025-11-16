class Reputacion:
    def __init__(self):
        self.reputacion = 70
        self.racha = 0   # entregas consecutivas sin penalizacion
        self.entregas_exitosas = 0  
        self.entregas_tempranas = 0
        self.entregas_a_tiempo = 0
        self.entregas_tardias = 0
        self.suma_pagos = 0
        self.penalizaciones = 0

    def _ajustar_rango(self):# Mantiene la reputación entre 0 y 100.
        self.reputacion = max(0, min(100, self.reputacion))

    # Determina el cambio de reputación segun tiempo de entrega.
    def _calcular_cambio_entrega(self, tiempo_limite, tiempo_restante):
        if tiempo_restante >= tiempo_limite * 0.2:
            self.entregas_tempranas += 1
            self.entregas_exitosas += 1
            return 5, False
        elif tiempo_restante >= 0:
            self.entregas_a_tiempo += 1
            self.entregas_exitosas += 1
            return 3, False
        else:
            # Entrega tardia: penalizada
            self.entregas_tardias += 1
            self.entregas_exitosas +=1
            atraso = abs(tiempo_restante)
            if atraso <= 30:
                self.penalizaciones += 1
                return -2, True
            elif atraso <= 120:
                self.penalizaciones += 1
                return -5, True
            else:
                self.penalizaciones += 1
                return -10, True

    # gestion de las entregas sin penalizaciones
    def _actualizar_racha(self, penalizado):
        if penalizado:
            self.racha = 0
        else:
            self.racha += 1
            if self.racha == 3:
                self.reputacion += 2
                self._ajustar_rango()
                self.racha = 0

    def registrar_entrega(self, paquete):  # registro de la entrega y su reputacion
        tiempo_limite = paquete.tiempo
        tiempo_restante = paquete.contador

        cambio, penalizado = self._calcular_cambio_entrega(
            tiempo_limite, tiempo_restante)

        self.reputacion += cambio
        self._ajustar_rango()
        self._actualizar_racha(penalizado)
        self.registrar_pago(paquete.payout)
        paquete.resetear_conteo()

        return cambio

    def registrar_pago(self, monto):  # registro de los pagos
        self.suma_pagos += monto

    def cancelar_pedido(self):  # cancelacion de pedidos
        self.penalizaciones += 1
        self.reputacion -= 4
        self._ajustar_rango()
        self.racha = 0

    def perder_paquete(self):  # perdida de pedidos
        self.penalizaciones += 1
        self.reputacion -= 6
        self._ajustar_rango()
        self.racha = 0

    def multiplicador_pago(self):  # multiplicador de pago
        if self.reputacion < 20:
            return 0
        mult = 1.0
        if self.reputacion >= 90:
            mult += 0.05
        return mult

    def game_over(self):  # game over si la reputacion cae debajo de 20
        return self.reputacion <= 20

    # ----- Serialización -----
    def to_dict(self):
        return {
            'reputacion': self.reputacion,
            'racha': self.racha,
            'entregas_exitosas': self.entregas_exitosas,
            'entregas_tempranas': getattr(self, 'entregas_tempranas', 0),
            'entregas_a_tiempo': getattr(self, 'entregas_a_tiempo', 0),
            'entregas_tardias': getattr(self, 'entregas_tardias', 0),
            'suma_pagos': self.suma_pagos,
            'penalizaciones': self.penalizaciones
        }

    @classmethod
    def from_dict(cls, data):
        obj = cls()
        obj.reputacion = data.get('reputacion', 70)
        obj.racha = data.get('racha', 0)
        obj.entregas_exitosas = data.get('entregas_exitosas', 0)
        obj.entregas_tempranas = data.get('entregas_tempranas', 0)
        obj.entregas_a_tiempo = data.get('entregas_a_tiempo', 0)
        obj.entregas_tardias = data.get('entregas_tardias', 0)
        obj.suma_pagos = data.get('suma_pagos', 0)
        obj.penalizaciones = data.get('penalizaciones', 0)
        return obj
