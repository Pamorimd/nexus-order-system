"""Testes do repositório em memória: persistência básica e acesso concorrente."""

import unittest
from concurrent.futures import ThreadPoolExecutor

from nexus.adapters.persistence.memory_repo import InMemoryOrderRepository
from nexus.domain.entities import Order, OrderItem
from nexus.domain.value_objects import Address, Money


def _build_order(order_id: str) -> Order:
    address = Address(
        street="Rua das Acácias",
        number="123",
        city="Campinas",
        state="SP",
        postal_code="13083852",
    )
    item = OrderItem("P1", "Item A", Money.from_float(10.0), 1, 1.0)
    return Order("cliente@example.com", address, [item], order_id=order_id)


class TestInMemoryOrderRepository(unittest.TestCase):
    def setUp(self) -> None:
        self.repo = InMemoryOrderRepository()

    def test_save_and_find_by_id(self) -> None:
        order = _build_order("ORD-1")
        self.repo.save(order)

        self.assertIs(self.repo.find_by_id("ORD-1"), order)
        self.assertIsNone(self.repo.find_by_id("ORD-INEXISTENTE"))

    def test_clear_removes_all_orders(self) -> None:
        self.repo.save(_build_order("ORD-1"))
        self.repo.clear()

        self.assertEqual(self.repo.list_all(), [])

    def test_concurrent_saves_do_not_lose_orders(self) -> None:
        total = 200

        def save_and_list(index: int) -> None:
            self.repo.save(_build_order(f"ORD-{index}"))
            self.repo.list_all()

        with ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(save_and_list, range(total)))

        self.assertEqual(len(self.repo.list_all()), total)
        for index in range(total):
            self.assertIsNotNone(self.repo.find_by_id(f"ORD-{index}"))


if __name__ == "__main__":
    unittest.main()
