from clases_base.pedidos import Packet
import json
import os


class PedidoFactory:  # creacion de un metodo factopry
    @staticmethod
    def crear_pedido(data):
        return Packet.from_dict(data)
