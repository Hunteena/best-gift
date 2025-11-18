
import uuid
from collections.abc import Iterable

import app.domain.models as domain
from app.service_layer import unit_of_work


def add_gift(
    name: str,
    description: str | None,
    qty: int | None,
    uow: unit_of_work.AbstractUnitOfWork,
) -> uuid.UUID:
    with uow:
        gift = domain.Gift(name, description, qty)
        uow.repo.add(gift)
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
        user = uow.repo.get_user_by_reference(reference=user_reference)
        if user is None:
            user = domain.User(reference=user_reference)
            uow.repo.add(user)
            
        wishlist = domain.Wishlist(title=title, user=user)

        wishlist.gifts = set(uow.repo.get(id=g) for g in (gifts or []))
        
        actual_giftgivers = set()
        for gg_ref in (giftgivers or []):
            giftgiver_user = uow.repo.get_user_by_reference(reference=gg_ref)
            if giftgiver_user is None:
                giftgiver_user = domain.User(reference=gg_ref)
                uow.repo.add(giftgiver_user)
            actual_giftgivers.add(giftgiver_user)
        wishlist.giftgivers = actual_giftgivers
        
        uow.repo.add(wishlist)
        uow.commit()


def reserve(gift_id: uuid.UUID, giftgiver: str, amount: int, uow: unit_of_work.AbstractUnitOfWork,) -> domain.Gift:
    request = domain.ReservationRequest(gift_id, giftgiver, amount)
    with uow:
        wishlists = uow.repo.list()
        gift = domain.reserve(request, wishlists)
        reserved = {"id": gift.id, "name": gift.name, "available_for_reservation": gift.available_for_reservation}
        uow.commit()
        return reserved
    