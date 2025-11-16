import time
from pathlib import Path

import pytest
import requests
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import clear_mappers, sessionmaker

from app import config
from app.adapters.orm import metadata, start_mappers


@pytest.fixture
def in_memory_db():
    engine = create_engine("sqlite:///:memory:")
    metadata.create_all(engine)
    return engine


@pytest.fixture
def session(in_memory_db):
    start_mappers()
    yield sessionmaker(bind=in_memory_db)()
    clear_mappers()


def wait_for_postgres_to_come_up(engine):
    deadline = time.time() + 10
    while time.time() < deadline:
        try:
            return engine.connect()
        except OperationalError:
            time.sleep(0.5)
    pytest.fail("Postgres never came up")


def wait_for_webapp_to_come_up():
    deadline = time.time() + 10
    url = config.get_api_url()
    while time.time() < deadline:
        try:
            return requests.get(url)
        except ConnectionError:
            time.sleep(0.5)
    pytest.fail("API never came up")


@pytest.fixture(scope="session")
def postgres_db():
    engine = create_engine(config.get_postgres_uri())
    wait_for_postgres_to_come_up(engine)
    metadata.create_all(engine)
    return engine


@pytest.fixture
def postgres_session(postgres_db):
    start_mappers()
    yield sessionmaker(bind=postgres_db)()
    clear_mappers()


@pytest.fixture
def add_data(postgres_session):
    """
    Example input:
    {
        "gifts": [
            {"id": ..., "name": ..., "description": ..., "qty": ...},
            ...
        ],
        "users": [
            {"reference": ...},
            ...
        ],
        "wishlists": [
            {
                "id": ...,
                "name": ...,
                "user_reference": ..., # the owner's reference
                "gifts": [...],  # list of gift ids
                "giftgivers": [...],  # list of user references
            },
            ...
        ]
    }
    """
    added_gift_ids = set()
    added_user_refs = set()
    added_wishlist_ids = set()

    def _add_data(data):
        # Add gifts
        for gift in data.get("gifts", []):
            postgres_session.execute(
                text(
                    "INSERT INTO gifts (id, name, description, qty) "
                    "VALUES (:id, :name, :description, :qty)"
                ),
                dict(
                    id=gift["id"],
                    name=gift["name"],
                    description=gift["description"],
                    qty=gift["qty"]
                ),
            )
            added_gift_ids.add(gift["id"])
            postgres_session.commit()

        # Add users
        for user in data.get("users", []):
            postgres_session.execute(
                text(
                    "INSERT INTO users (reference) "
                    "VALUES (:reference)"
                ),
                dict(
                    reference=user["reference"],
                ),
            )
            added_user_refs.add(user["reference"])
            postgres_session.commit()

        # Add wishlists
        for wishlist in data.get("wishlists", []):
            postgres_session.execute(
                text(
                    "INSERT INTO wishlists (id, title, user_reference) "
                    "VALUES (:id, :name, :user_reference)"
                ),
                dict(
                    id=wishlist["id"],
                    name=wishlist.get("name", ""),
                    user_reference=wishlist["user_reference"]
                ),
            )
            added_wishlist_ids.add(wishlist["id"])
            postgres_session.commit()

            # Link gifts to this wishlist 
            for gift_id in wishlist.get("gifts", []):
                postgres_session.execute(
                    text(
                        "INSERT INTO wishlist_gifts (wishlist_id, gift_id) "
                        "VALUES (:wishlist_id, :gift_id)"
                    ),
                    dict(wishlist_id=wishlist["id"], gift_id=gift_id),
                )
            # Link giftgivers (users) to this wishlist
            for giftgiver in wishlist.get("giftgivers", []):
                postgres_session.execute(
                    text(
                        "INSERT INTO wishlist_giftgivers (wishlist_id, giftgiver_reference) "
                        "VALUES (:wishlist_id, :giftgiver_reference)"
                    ),
                    dict(wishlist_id=wishlist["id"], giftgiver_reference=giftgiver),
                )
            postgres_session.commit()

    yield _add_data

    # Teardown: clean up all inserted data (order matters - remove children before parents)
    # Remove links in wishlist_gifts
    for wid in added_wishlist_ids:
        postgres_session.execute(
            text("DELETE FROM wishlist_gifts WHERE wishlist_id = :wid"),
            dict(wid=wid),
        )
        postgres_session.execute(
            text("DELETE FROM wishlist_giftgivers WHERE wishlist_id = :wid"),
            dict(wid=wid),
        )
    postgres_session.commit()

    # Remove wishlists
    for wid in added_wishlist_ids:
        postgres_session.execute(
            text("DELETE FROM wishlists WHERE id = :wid"),
            dict(wid=wid),
        )
    postgres_session.commit()

    # Remove gifts (after removing from wishlists)
    for gid in added_gift_ids:
        postgres_session.execute(
            text("DELETE FROM reservations WHERE gift_id = :gid"),
            dict(gid=gid),
        )
        postgres_session.execute(
            text("DELETE FROM reservation_requests WHERE gift = :gid"),
            dict(gid=gid),
        )
        postgres_session.execute(
            text("DELETE FROM gifts WHERE id = :gid"),
            dict(gid=gid),
        )
    postgres_session.commit()

    # Remove users (after removing wishlists)
    for ref in added_user_refs:
        postgres_session.execute(
            text("DELETE FROM users WHERE reference = :ref"),
            dict(ref=ref),
        )
    postgres_session.commit()


@pytest.fixture
def restart_api():
    (Path(__file__).parent.parent / "entrypoints" / "flask_app.py").touch()
    time.sleep(0.5)
    wait_for_webapp_to_come_up()