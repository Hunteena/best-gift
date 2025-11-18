
import uuid
from collections.abc import Iterable

import app.domain.models as domain
from app.adapters.repository import AbstractRepository


def add_gift(
    name: str,
    description: str | None,
    qty: int | None,
    repo: AbstractRepository,
    session
) -> uuid.UUID:
    gift = domain.Gift(name, description, qty)
    repo.add(gift)
    session.commit()
    return gift.id

def add_wishlist(
    title: str,
    user_reference: str,
    gifts: Iterable[str] | None = None,
    giftgivers: Iterable[str] | None = None,
    repo: AbstractRepository = None,
    session = None
) -> None:
    user = repo.get_user_by_reference(reference=user_reference)
    if user is None:
        user = domain.User(reference=user_reference)
        repo.add(user)
        
    wishlist = domain.Wishlist(title=title, user=user)

    wishlist.gifts = set(repo.get(id=g) for g in (gifts or []))
    
    actual_giftgivers = set()
    for gg_ref in (giftgivers or []):
        giftgiver_user = repo.get_user_by_reference(reference=gg_ref)
        if giftgiver_user is None:
            giftgiver_user = domain.User(reference=gg_ref)
            repo.add(giftgiver_user)
        actual_giftgivers.add(giftgiver_user)
    wishlist.giftgivers = actual_giftgivers
    
    repo.add(wishlist)
    session.commit()


def reserve(gift_id: uuid.UUID, giftgiver: str, amount: int, repo: AbstractRepository, session) -> domain.Gift:
    request = domain.ReservationRequest(gift_id, giftgiver, amount)
    wishlists = repo.list()
    gift = domain.reserve(request, wishlists)
    session.commit()
    return gift
    