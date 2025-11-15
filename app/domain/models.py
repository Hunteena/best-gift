import dataclasses
import uuid
from datetime import datetime


class NotAvailable(Exception):
    pass

class NotFound(Exception):
    pass

@dataclasses.dataclass(unsafe_hash=True)
class User:
    reference: str


@dataclasses.dataclass(unsafe_hash=True)
class ReservationRequest:
    gift: str
    giftgiver: str
    amount: int


class Gift:
    def __init__(self, name: str, description: str = None, qty: int = 1):
        self.id = uuid.uuid4()
        self.name = name
        self.description = description
        self.qty = qty
        self._reservations: set[ReservationRequest] = set()

    @property
    def available_for_reservation(self) -> int:
        return self.qty - sum(r.amount for r in self._reservations)

    def _get_giftgiver_reservation(self, giftgiver: str) -> ReservationRequest | None:
        for r in self._reservations:
            if r.giftgiver == giftgiver:
                return r
        return None

    def reserve(self, reservation: ReservationRequest):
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

    def __eq__(self, other):
        if not isinstance(other, Gift):
            return False
        return self.id == other.id

    def __hash__(self):
        return hash(self.id)

    def __repr__(self) -> str:
        return f"<Gift: {self.id} - {self.name}>"


class Wishlist:
    def __init__(self, user: User, title: str, date: datetime = None):
        self.id = uuid.uuid4()
        self.user_reference = user.reference
        self.title = title
        self.date = date
        self.gifts: set[Gift] = set()
        self.giftgivers: set[User] = set()

    def has_giftgiver(self, giftgiver: str) -> bool:
        return giftgiver in (user.reference for user in self.giftgivers)

    def get_gift(self, gift: str) -> Gift | None:
        for g in self.gifts:
            if str(g.id) == gift:
                return g
        return None

    def __repr__(self):
        return f"<Wishlist: {self.gifts}, {self.giftgivers}>"


def reserve(reservation: ReservationRequest, wishlists: list[Wishlist]):
    gift = None
    if not wishlists:
        raise NotFound("No wishlists found")
    for wishlist in wishlists:
        if not wishlist.has_giftgiver(reservation.giftgiver):
            continue
        gift = wishlist.get_gift(reservation.gift)
        break

    if gift:
        gift.reserve(reservation)
    else:
        raise NotFound("No wishlist with this gift available for this giftgiver found")
