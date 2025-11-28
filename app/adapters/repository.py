import uuid
from typing import Protocol

from sqlalchemy import select

from app.adapters.orm import User
from app.domain.models import Gift, Wishlist


class AbstractRepository(Protocol):
    def add(self, obj):
        pass

    def get(self, id: uuid.UUID):
        pass

    def list(self):
        pass


class GiftRepository(AbstractRepository):
    def __init__(self, session):
        self.session = session

    def add(self, gift):
        self.session.add(gift)

    def get(self, id: uuid.UUID):
        gift = self.session.get(Gift, id)
        return gift

    def list(self):
        return self.session.query(Gift).all()


class WishlistRepository(AbstractRepository):
    def __init__(self, session):
        self.session = session

    def add(self, wishlist):
        self.session.add(wishlist)

    def get(self, id: uuid.UUID):
        wishlist = self.session.get(Wishlist, id)
        return wishlist

    def list(self, giftgiver: str | None = None):
        if giftgiver:
            stmt = select(Wishlist).where(Wishlist.giftgivers == giftgiver)
        else:
            stmt = select(Wishlist)
        return self.session.scalars(stmt)


class UserRepository(AbstractRepository):
    def __init__(self, session):
        self.session = session

    def add(self, user):
        self.session.add(user)

    def get(self, reference: str):
        return self.session.get(User, reference)

    def list(self):
        stmt = select(User)
        return self.session.scalars(stmt)
