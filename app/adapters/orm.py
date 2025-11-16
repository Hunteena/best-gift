

import uuid

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Table, Uuid
from sqlalchemy.orm import registry, relationship
from sqlalchemy.sql.functions import now

from app.domain.models import Gift, ReservationRequest, User, Wishlist

mapper_registry = registry()
metadata = mapper_registry.metadata

reservation_requests = Table(
    'reservation_requests',
    metadata,
    Column[int]('id', Integer, primary_key=True, autoincrement=True),
    Column('gift', String),
    Column('giftgiver', String),
    Column('amount', Integer),
)

gifts = Table(
    'gifts',
    metadata,
    Column[uuid.UUID]('id', Uuid, primary_key=True),
    Column('name', String),
    Column('description', String),
    Column('qty', Integer),
)

reservations = Table(
    'reservations',
    metadata,
    Column[int]('id', Integer, primary_key=True, autoincrement=True),
    Column('reservation_request_id', Integer, ForeignKey('reservation_requests.id')),
    Column[uuid.UUID]('gift_id', Uuid, ForeignKey('gifts.id')),
)

users = Table(
    'users',
    metadata,
    Column('reference', String, primary_key=True)
)

wishlists = Table(
    'wishlists',
    metadata,
    Column('id', Uuid, primary_key=True),
    Column('user_reference', String, ForeignKey('users.reference')),
    Column('title', String),
    Column('date', DateTime, default=now()),
)

wishlist_gifts = Table(
    'wishlist_gifts',
    metadata,
    Column('wishlist_id', Uuid, ForeignKey('wishlists.id')),
    Column('gift_id', Uuid, ForeignKey('gifts.id')),
)

wishlist_giftgivers = Table(
    'wishlist_giftgivers',
    metadata,
    Column('wishlist_id', Uuid, ForeignKey('wishlists.id')),
    Column('giftgiver_reference', String, ForeignKey('users.reference')),
)

def start_mappers():
    reservation_requests_mapper = mapper_registry.map_imperatively(ReservationRequest, reservation_requests)
    mapper_registry.map_imperatively(User, users)
    mapper_registry.map_imperatively(
        Gift,
        gifts,
        properties={
            '_reservations': relationship(
                reservation_requests_mapper,
                secondary=reservations,
                collection_class=set,
            )
        }
    )
    mapper_registry.map_imperatively(
        Wishlist,
        wishlists,
        properties={
            "gifts": relationship(
                Gift,
                secondary=wishlist_gifts,
                collection_class=set,
                backref="wishlists"
            ),
            "giftgivers": relationship(
                User,
                secondary=wishlist_giftgivers,
                collection_class=set,
            ),
        },
    )
