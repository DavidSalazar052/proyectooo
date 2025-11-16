import pygame
# clase stats utilizada en los eventos de game


class Stats:
    def __init__(self):
        self.tiempo_inicio = pygame.time.get_ticks()
        self.retrocesos = 0
        self.paquetes_recogidos = 0

    @property
    def tiempo_actual(self):
        return (pygame.time.get_ticks() - self.tiempo_inicio) // 1000

    def registrar_retroceso(self):
        self.retrocesos += 1

    def registrar_paquete(self):
        self.paquetes_recogidos += 1

    def registrar_entrega_exitosa(
            self,
            reputacion_sistema,
            tiempo_estimado,
            tiempo_real):
        reputacion_sistema.entrega_a_tiempo()

    def registrar_cancelacion(self, reputacion_sistema):
        reputacion_sistema.cancelar_pedido()

    def registrar_paquete_perdido(self, reputacion_sistema):
        reputacion_sistema.perder_paquete()
