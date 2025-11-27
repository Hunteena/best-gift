import uuid
from collections.abc import Iterable

from app.domain.models import Gift, ReservationRequest, Wishlist
from app.domain.models import reserve as domain_reserve
from app.service_layer import unit_of_work


def add_gift(
    name: str,
    description: str | None,
    qty: int | None,
    uow: unit_of_work.AbstractUnitOfWork,
) -> uuid.UUID:
    with uow:
        gift = Gift(name, description, qty)
        uow.gifts.add(gift)
        uow.commit()
        return gift.id


def add_wishlist(
    title: str,
    user_reference: str,
    gifts: Iterable[str] | None,
    giftgivers: Iterable[str] | None,
    uow: unit_of_work.AbstractUnitOfWork,
) -> None:
    with uow:
        wishlist = Wishlist(title=title, user=user_reference)
        wishlist.gifts = set(uow.gifts.get(id=g) for g in (gifts or []))
        wishlist.giftgivers = wishlist.giftgivers.union(giftgivers)

        uow.wishlists.add(wishlist)
        uow.commit()


def reserve(
    gift_id: str,
    giftgiver: str,
    amount: int,
    uow: unit_of_work.AbstractUnitOfWork,
) -> Gift:
    request = ReservationRequest(gift_id, giftgiver, amount)
    with uow:
        wishlists = uow.wishlists.list()
        gift = domain_reserve(request, wishlists)
        reserved = {"id": gift.id, "name": gift.name, "available_for_reservation": gift.available_for_reservation}
        uow.commit()
        return reserved
