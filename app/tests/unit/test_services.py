import uuid

import pytest

from app.adapters.repository import AbstractRepository
from app.domain.models import Gift, NotFound, User, Wishlist
from app.service_layer import services, unit_of_work


class FakeRepository(AbstractRepository):
    def __init__(self, gifts, wishlists):
        self._gifts = set(gifts)
        self._wishlists = set(wishlists)
        self._users = set([User("recipient")])

    def add(self, obj):
        match obj:
            case Gift():
                self._gifts.add(obj)
            case Wishlist():
                self._wishlists.add(obj)
            case User():
                self._users.add(obj)
            case _:
                raise NotImplementedError

    def get(self, id: uuid.UUID):
        return next((gift for gift in self._gifts if gift.id == id), None)

    def get_user_by_reference(self, reference: str):
        user = next((u for u in self._users if u.reference == reference), None)
        return user

    def list(self):
        return self._wishlists
    

class FakeUnitOfWork(unit_of_work.AbstractUnitOfWork):
    def __init__(self):
        self.repo = FakeRepository([], [])
        self.committed = False

    def commit(self):
        self.committed = True

    def rollback(self):
        pass


def test_add_gift():
    uow = FakeUnitOfWork()

    gift_id = services.add_gift("Teddy Bear", "A fluffy teddy bear", 1, uow)

    assert uow.repo.get(gift_id).id == gift_id

def test_add_wishlist():
    uow = FakeUnitOfWork()
    gift_id = services.add_gift("Teddy Bear", "A fluffy teddy bear", 1, uow)

    services.add_wishlist("wishlist", "recipient", [gift_id], ["giftgiver"], uow)
    wishlists = uow.repo.list()

    assert wishlists
    assert len(wishlists) == 1
    assert wishlists.pop().gifts.pop().id == gift_id 

def test_can_reserve():
    uow = FakeUnitOfWork()
    gift_id = services.add_gift("Teddy Bear", "A fluffy teddy bear", 1, uow)
    services.add_wishlist("wishlist", "recipient", [gift_id], ["giftgiver"], uow)

    reserved = services.reserve(gift_id, "giftgiver", 1, uow)

    assert reserved is not None
    assert reserved["id"] == gift_id
    assert reserved["available_for_reservation"] == 0

def test_error_for_invalid_gift_id():
    uow = FakeUnitOfWork()
    gift_id = services.add_gift("Teddy Bear", "A fluffy teddy bear", 1, uow)
    services.add_wishlist("wishlist", "recipient", [gift_id], ["giftgiver"], uow)

    with pytest.raises(NotFound):
        services.reserve(uuid.uuid4(), "giftgiver", 1, uow)

def test_commits():
    uow = FakeUnitOfWork()
    gift_id = services.add_gift("Teddy Bear", "A fluffy teddy bear", 1, uow)
    services.add_wishlist("wishlist", "recipient", [gift_id], ["giftgiver"], uow)

    services.reserve(gift_id, "giftgiver", 1, uow)

    assert uow.committed
