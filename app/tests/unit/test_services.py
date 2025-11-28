import uuid

import pytest

from app.adapters.repository import AbstractRepository
from app.domain.models import NotFound
from app.service_layer import services, unit_of_work


class FakeGiftRepository(AbstractRepository):
    def __init__(self, gifts=None):
        self._gifts = set(gifts or [])

    def add(self, gift):
        self._gifts.add(gift)

    def get(self, id: uuid.UUID):
        return next((gift for gift in self._gifts if gift.id == id), None)

    def list(self):
        return list(self._gifts)


class FakeWishlistRepository(AbstractRepository):
    def __init__(self, wishlists=None):
        self._wishlists = set(wishlists or [])

    def add(self, wishlist):
        # wishlist.giftgivers is association_proxy for wishlist.users
        wishlist.giftgivers = list(user.reference for user in wishlist.users)
        self._wishlists.add(wishlist)

    def get(self, id: uuid.UUID):
        return next((wishlist for wishlist in self._wishlists if wishlist.id == id), None)

    def list(self, giftgiver: str = None):
        if giftgiver is None:
            return list(self._wishlists)
        return [wishlist for wishlist in self._wishlists if giftgiver in wishlist.giftgivers]


class FakeUserRepository(AbstractRepository):
    def __init__(self, users=None):
        self._users = set(users or [])

    def add(self, user):
        self._users.add(user)

    def get(self, reference: str):
        return next((user for user in self._users if user.reference == reference), None)

    def list(self):
        return list(self._users)


class FakeUnitOfWork(unit_of_work.AbstractUnitOfWork):
    def __init__(self):
        self.gifts = FakeGiftRepository([])
        self.wishlists = FakeWishlistRepository([])
        self.users = FakeUserRepository([])
        self.committed = False

    def commit(self):
        self.committed = True

    def rollback(self):
        pass


def test_add_gift():
    uow = FakeUnitOfWork()

    gift_id = services.add_gift("Teddy Bear", "A fluffy teddy bear", 1, uow)

    assert uow.gifts.get(gift_id).id == gift_id


def test_add_wishlist():
    uow = FakeUnitOfWork()
    gift_id = services.add_gift("Teddy Bear", "A fluffy teddy bear", 1, uow)

    services.add_wishlist("wishlist", "recipient", [gift_id], ["giftgiver"], uow)
    wishlists = uow.wishlists.list()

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
