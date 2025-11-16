import app.domain.models as domain
from app.adapters.repository import AbstractRepository


def reserve(request: domain.ReservationRequest, repo: AbstractRepository, session) -> bool:
    wishlists = repo.list()
    domain.reserve(request, wishlists)
    session.commit()
    return True
    