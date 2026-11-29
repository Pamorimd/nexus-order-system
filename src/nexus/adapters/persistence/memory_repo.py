"""Adaptador de persistência em memória (In-Memory Repository).

Implementa a porta OrderRepositoryPort (Arquitetura Hexagonal e DIP).
"""

from __future__ import annotations

from threading import RLock

from nexus.domain.entities import Order
from nexus.domain.ports import OrderRepositoryPort


class InMemoryOrderRepository(OrderRepositoryPort):
    """Repositório em memória, com acesso ao dicionário protegido por lock.

    O lock garante que `save`, `find_by_id`, `list_all` e `clear` não se
    intercalem entre threads. Os objetos `Order` são guardados por referência
    (sem cópia), pois os casos de uso buscam, alteram e salvam o pedido.
    """

    def __init__(self) -> None:
        self._orders: dict[str, Order] = {}
        self._lock = RLock()

    def save(self, order: Order) -> None:
        with self._lock:
            self._orders[order.order_id] = order

    def find_by_id(self, order_id: str) -> Order | None:
        with self._lock:
            return self._orders.get(order_id)

    def list_all(self) -> list[Order]:
        with self._lock:
            return list(self._orders.values())

    def clear(self) -> None:
        """Limpa o repositório (útil para suíte de testes)."""
        with self._lock:
            self._orders.clear()
