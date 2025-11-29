import uuid
from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Table, Uuid
from sqlalchemy.ext.associationproxy import association_proxy
from sqlalchemy.orm import registry, relationship
from sqlalchemy.sql.functions import now

from app.domain.models import Gift, ReservationRequest, Wishlist

mapper_registry = registry()
metadata = mapper_registry.metadata


class User:
    def __init__(self, reference: str):
        self.reference = reference

    def __repr__(self) -> str:
        return f"<User: {self.reference}>"


users = Table("users", metadata, Column[str]("reference", String, primary_key=True))

reservation_requests = Table(
    "reservation_requests",
    metadata,
    Column[int]("id", Integer, primary_key=True, autoincrement=True),
    Column[uuid.UUID]("gift", Uuid),
    Column[str]("giftgiver", String),
    Column[int]("amount", Integer),
)

gifts = Table(
    "gifts",
    metadata,
    Column[uuid.UUID]("id", Uuid, primary_key=True),
    Column[str]("name", String),
    Column[str]("description", String),
    Column[int]("qty", Integer),
    Column("version_number", Integer, nullable=False, server_default="0"),
)

reservations = Table(
    "reservations",
    metadata,
    Column[int]("id", Integer, primary_key=True, autoincrement=True),
    Column[int]("reservation_request_id", Integer, ForeignKey("reservation_requests.id")),
    Column[uuid.UUID]("gift_id", Uuid, ForeignKey("gifts.id")),
)
wishlists = Table(
    "wishlists",
    metadata,
    Column[uuid.UUID]("id", Uuid, primary_key=True),
    Column[str]("user_reference", String),
    Column[str]("title", String),
    Column[datetime]("date", DateTime, default=now()),
)

wishlist_gifts = Table(
    "wishlist_gifts",
    metadata,
    Column[uuid.UUID]("wishlist_id", Uuid, ForeignKey("wishlists.id"), primary_key=True),
    Column[uuid.UUID]("gift_id", Uuid, ForeignKey("gifts.id"), primary_key=True),
)

wishlist_giftgivers = Table(
    "wishlist_giftgivers",
    metadata,
    Column[uuid.UUID]("wishlist_id", Uuid, ForeignKey("wishlists.id"), primary_key=True),
    Column[str]("giftgiver_reference", String, ForeignKey("users.reference"), primary_key=True),
)


def start_mappers():
    mapper_registry.map_imperatively(ReservationRequest, reservation_requests)
    mapper_registry.map_imperatively(
        User,
        users,
    )
    mapper_registry.map_imperatively(
        Gift,
        gifts,
        properties={
            "_reservations": relationship(
                ReservationRequest,
                secondary=reservations,
                collection_class=set,
            )
        },
    )
    mapper_registry.map_imperatively(
        Wishlist,
        wishlists,
        properties={
            "gifts": relationship(
                Gift,
                secondary=wishlist_gifts,
                collection_class=set,
                backref="wishlists",
            ),
            "users": relationship(
                User,
                secondary=wishlist_giftgivers,
                collection_class=set,
            ),
        },
    )
    Wishlist.giftgivers = association_proxy("users", "reference", creator=None)
    # IMPORTANT: If you add more association_proxy attributes to mapped classes,
    # remember to manually clear them in pytest fixtures after close_mapper()
    # to prevent side effects between tests.
