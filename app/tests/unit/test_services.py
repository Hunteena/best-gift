import uuid

import pytest

from app.adapters.repository import AbstractRepository
from app.domain.models import Gift, NotFound, ReservationRequest, User, Wishlist
from app.service_layer import services


class FakeRepository(AbstractRepository):
    def __init__(self, gifts, wishlists):
        self._gifts = set(gifts)
        self._wishlists = set(wishlists)

    def add(self, gift):
        self._gifts.add(gift)

    def get(self, id: uuid.UUID):
        return next(gift for gift in self._gifts if gift.id == id)

    def list(self):
        return self._wishlists


class FakeSession:
    committed = False

    def commit(self):
        self.committed = True


def test_can_reserve():
    gift = Gift("Teddy Bear")
    reservation_request = ReservationRequest(str(gift.id), "giftgiver", 1)
    wishlist = Wishlist(User("recipient"), "new list")
    wishlist.gifts = [gift]
    wishlist.giftgivers = [User("giftgiver")]
    repo = FakeRepository([gift], [wishlist])

    reserved = services.reserve(reservation_request, repo, FakeSession())

    assert reserved

def test_error_for_invalid_gift_id():
    gift = Gift("Teddy Bear")
    reservation_request = ReservationRequest(str(uuid.uuid4()), "giftgiver", 1)
    wishlist = Wishlist(User("recipient"), "new list")
    wishlist.gifts = [gift]
    wishlist.giftgivers = [User("giftgiver")]
    repo = FakeRepository([gift], [wishlist])

    with pytest.raises(NotFound):
        services.reserve(reservation_request, repo, FakeSession())

def test_commits():
    gift = Gift("Teddy Bear")
    reservation_request = ReservationRequest(str(gift.id), "giftgiver", 1)
    wishlist = Wishlist(User("recipient"), "new list")
    wishlist.gifts = [gift]
    wishlist.giftgivers = [User("giftgiver")]
    repo = FakeRepository([gift], [wishlist])
    session = FakeSession()

    services.reserve(reservation_request, repo, session)

    assert session.committed