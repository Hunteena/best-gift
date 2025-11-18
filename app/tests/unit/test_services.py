import uuid

import pytest

from app.adapters.repository import AbstractRepository
from app.domain.models import Gift, NotFound, User, Wishlist
from app.service_layer import services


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


class FakeSession:
    committed = False

    def commit(self):
        self.committed = True

def test_add_gift():
    repo, session = FakeRepository([], []), FakeSession()

    gift_id = services.add_gift("Teddy Bear", "A fluffy teddy bear", 1, repo, session)

    assert repo.get(gift_id).id == gift_id

def test_add_wishlist():
    repo, session = FakeRepository([], []), FakeSession()
    gift_id = services.add_gift("Teddy Bear", "A fluffy teddy bear", 1, repo, session)

    services.add_wishlist("wishlist", "recipient", [gift_id], ["giftgiver"], repo, session)
    wishlists = repo.list()

    assert wishlists
    assert len(wishlists) == 1
    assert wishlists.pop().gifts.pop().id == gift_id 

def test_can_reserve():
    repo, session = FakeRepository([], []), FakeSession()
    gift_id = services.add_gift("Teddy Bear", "A fluffy teddy bear", 1, repo, session)
    services.add_wishlist("wishlist", "recipient", [gift_id], ["giftgiver"], repo, session)

    reserved = services.reserve(gift_id, "giftgiver", 1, repo, FakeSession())

    assert reserved

def test_error_for_invalid_gift_id():
    repo, session = FakeRepository([], []), FakeSession()
    gift_id = services.add_gift("Teddy Bear", "A fluffy teddy bear", 1, repo, session)
    services.add_wishlist("wishlist", "recipient", [gift_id], ["giftgiver"], repo, session)

    with pytest.raises(NotFound):
        services.reserve(uuid.uuid4(), "giftgiver", 1, repo, FakeSession())

def test_commits():
    repo, session = FakeRepository([], []), FakeSession()
    gift_id = services.add_gift("Teddy Bear", "A fluffy teddy bear", 1, repo, session)
    services.add_wishlist("wishlist", "recipient", [gift_id], ["giftgiver"], repo, session)

    services.reserve(gift_id, "giftgiver", 1, repo, FakeSession())

    assert session.committed