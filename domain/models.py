import dataclasses
import uuid
from datetime import datetime


class NotAvailable(Exception):
    pass

class NotFound(Exception):
    pass

@dataclasses.dataclass(frozen=True)
class User:
    reference: str


@dataclasses.dataclass(frozen=True)
class Reservation:
    gift: str
    giftgiver: str
    amount: int


class Gift:
    def __init__(self, name: str, description: str = None, qty: int = 1):
        self.id = uuid.uuid4()
        self.name = name
        self.description = description
        self.qty = qty
        self._reservations: set[Reservation] = set()

    @property
    def available_for_reservation(self) -> int:
        return self.qty - sum(r.amount for r in self._reservations)

    def _get_giftgiver_reservation(self, giftgiver: str) -> Reservation | None:
        for r in self._reservations:
            if r.giftgiver == giftgiver:
                return r
        return None

    def book(self, reservation: Reservation):
        existing_reservation = self._get_giftgiver_reservation(reservation.giftgiver)
        if existing_reservation:
            if existing_reservation == reservation:
                return
            if self.available_for_reservation + existing_reservation.amount >= reservation.amount:
                self._reservations.discard(existing_reservation)
                self._reservations.add(reservation)
                return
            else:
                raise NotAvailable
        if self.available_for_reservation >= reservation.amount:
            self._reservations.add(reservation)
        else:
            raise NotAvailable


class Wishlist:
    def __init__(self, title: str, date: datetime = None):
        # self.user = user
        self.title = title
        # self.date = date
        self.gifts: list[Gift] = []
        self.giftgivers: list[User] = []


def get_gift_for_reservation(reservation: Reservation, wishlists: list[Wishlist]) -> Gift:
    for wishlist in wishlists:
        if reservation.giftgiver not in (g.reference for g in wishlist.giftgivers):
            continue
        try:
            return next(g for g in wishlist.gifts if reservation.gift == g.id)
        except StopIteration:
            continue
    else:
        raise NotFound()

def book(reservation: Reservation, wishlists: list[Wishlist]):
    gift = get_gift_for_reservation(reservation, wishlists)

    gift.book(reservation)
