import dataclasses
import uuid
from datetime import datetime


class NotAvailable(Exception):
    pass


class NotFound(Exception):
    pass


class AlreadyExists(Exception):
    pass


@dataclasses.dataclass(unsafe_hash=True)
class ReservationRequest:
    gift: uuid.UUID
    giftgiver: str
    amount: int

    def __post_init__(self):
        if not isinstance(self.gift, uuid.UUID):
            self.gift = uuid.UUID(self.gift)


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
        needed = reservation.amount
        available = self.available_for_reservation

        if existing_reservation:
            if existing_reservation == reservation:
                raise AlreadyExists(f"Reservation {reservation} already exists")
            # Temporarily free up previously reserved amount
            available += existing_reservation.amount
            self._reservations.discard(existing_reservation)

        if available >= needed:
            self._reservations.add(reservation)
        else:
            if existing_reservation:
                # restore reservation since we couldn't update it
                self._reservations.add(existing_reservation)
            raise NotAvailable("Not enough available gifts to reserve the requested amount.")

    def __eq__(self, other):
        if not isinstance(other, Gift):
            return False
        return self.id == other.id

    def __hash__(self):
        return hash(self.id)

    def __repr__(self) -> str:
        return f"<Gift: {self.id} - {self.name}>"


class Wishlist:
    def __init__(self, user: str, title: str, date: datetime = None):
        self.id = uuid.uuid4()
        self.user = user
        self.title = title
        self.date = date
        self.gifts: set[Gift] = set()
        self.giftgivers: set[str] = set()

    def get_gift_for_giftgiver(self, gift_id, giftgiver) -> Gift | None:
        if not any(user == giftgiver for user in self.giftgivers):
            return None
        for g in self.gifts:
            if g.id == gift_id:
                return g
        return None

    def __repr__(self):
        return f"<Wishlist {self.id}: {self.gifts}, {self.giftgivers}>"


def reserve(reservation: ReservationRequest, wishlists: list[Wishlist]):
    if not wishlists:
        raise NotFound("No wishlists found")
    for wishlist in wishlists:
        if gift := wishlist.get_gift_for_giftgiver(reservation.gift, reservation.giftgiver):
            break
    else:
        raise NotFound("No wishlist with this gift available for this giftgiver found")

    gift.reserve(reservation)
    return gift
