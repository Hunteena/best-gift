import uuid
from typing import Protocol

from app.domain.models import Gift, Wishlist


class AbstractRepository(Protocol):
    def add(self, obj):
        pass

    def get(self, id: uuid.UUID):
        pass

    def get_user_by_reference(self, reference: str):
        pass

    def list(self):
        pass


class SqlAlchemyRepository(AbstractRepository):
    def __init__(self, session):
        self.session = session

    def add(self, obj):
        self.session.add(obj)

    def get(self, id: uuid.UUID):
        gift = self.session.get(Gift, id)
        return gift

    def list(self):
        return self.session.query(Wishlist).all()
