import uuid
from typing import Protocol

from domain.models import ReservationRequest, Gift


class AbstractRepository(Protocol):
    def add(self, gift: Gift):
        pass

    def get(self, id: uuid.UUID):
        pass

class SqlAlchemyRepository(AbstractRepository):
    def __init__(self, session):
        self.session = session

    def add(self, gift: Gift):
        self.session.add(gift)

    def get(self, id: uuid.UUID):
        gift = self.session.get(Gift, id)
        return gift
        