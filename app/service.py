from repository import AbstractRepository

import domain.models as domain


def reserve(request: domain.ReservationRequest, repo: AbstractRepository, session) -> bool:
    wishlists = repo.list()
    domain.reserve(request, wishlists)
    session.commit()
    return True
    