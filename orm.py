from typing import Any


from datetime import datetime
import uuid

from sqlalchemy import Column, ForeignKey, Integer, Table, String, DateTime, Uuid
from sqlalchemy.orm import registry, relationship

from domain.models import ReservationRequest, Gift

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

# wishlists = Table(
#     'wishlists',
#     metadata,
#     Column('id', String, primary_key=True),
#     Column('user_reference', String),
#     Column('title', String),
#     Column('date', DateTime),
# )

# wishlist_gifts = Table(
#     'wishlist_gifts',
#     metadata,
#     Column('wishlist_id', String),
#     Column('gift_id', String),
#     ForeignKey('wishlists.id'),
#     ForeignKey('gifts.id'),
# )

# wishlist_giftgivers = Table(
#     'wishlist_giftgivers',
#     metadata,
#     Column('wishlist_id', String),
#     Column('giftgiver_reference', String),
#     ForeignKey('wishlists.id'),
# )

def start_mappers():
    reservation_requests_mapper = mapper_registry.map_imperatively(ReservationRequest, reservation_requests)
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
