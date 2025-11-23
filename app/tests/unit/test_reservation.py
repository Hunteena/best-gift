import pytest

from app.domain.models import AlreadyExists, Gift, NotAvailable, NotFound, ReservationRequest, Wishlist, reserve


def make_wishlist_and_reservation(gift_qty: int = 1, amount_to_reserve: int = 1):
    gift = Gift("gift", qty=gift_qty)
    giftgiver = "giftgiver"
    wishlist = Wishlist("recipient", "wishlist")
    wishlist.gifts.add(gift)
    wishlist.giftgivers.add(giftgiver)
    reservation = ReservationRequest(gift=gift.id, giftgiver=giftgiver, amount=amount_to_reserve)
    return wishlist, reservation


def test_gift_reservation_reduces_available_gift_quantity():
    wishlist, reservation = make_wishlist_and_reservation()

    reserve(reservation, [wishlist])

    assert wishlist.gifts.pop().available_for_reservation == 0


def test_cannot_reserve_gift_if_not_available():
    wishlist, reservation = make_wishlist_and_reservation(1, 2)

    with pytest.raises(NotAvailable):
        reserve(reservation, [wishlist])


def test_gift_reservation_is_idempotent():
    wishlist, reservation = make_wishlist_and_reservation(2, 1)
    reserve(reservation, [wishlist])

    with pytest.raises(AlreadyExists):
        reserve(reservation, [wishlist])


def test_update_reservation():
    wishlist, reservation = make_wishlist_and_reservation(3, 1)
    new_reservation = ReservationRequest(reservation.gift, reservation.giftgiver, amount=2)

    reserve(reservation, [wishlist])
    reserve(new_reservation, [wishlist])

    assert wishlist.gifts.pop().available_for_reservation == 1


def test_cannot_reserve_if_is_not_wishlist_giftgiver():
    wishlist, _ = make_wishlist_and_reservation()
    reservation = ReservationRequest(str(wishlist.gifts.pop().id), "random user", 1)

    with pytest.raises(NotFound):
        reserve(reservation, [wishlist])


def test_cannot_reserve_if_gift_not_found():
    wishlist, reservation = make_wishlist_and_reservation()
    wishlist.gifts = []

    with pytest.raises(NotFound):
        reserve(reservation, [wishlist])
