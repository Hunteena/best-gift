import threading
import time
import traceback
import uuid

import pytest
from sqlalchemy import text

from app.domain.models import ReservationRequest
from app.service_layer import unit_of_work
from app.tests.random_refs import random_user_reference


def insert_gift(session, id: uuid.UUID, name: str, description: str, qty: int, gift_version: int = 1):
    session.execute(
        text(
            "INSERT INTO gifts (id, name, description, qty, version_number)"
            "VALUES (:id, :name, :description, :qty, :version)"
        ),
        dict(id=id.hex, name=name, description=description, qty=qty, version=gift_version),
    )


def get_available_for_reservation(session, gift_id: uuid.UUID):
    [[result]] = session.execute(
        text(
            "SELECT qty - COALESCE(SUM(rr.amount), 0) AS available "
            "FROM gifts g "
            "LEFT JOIN reservations r ON g.id = r.gift_id "
            "LEFT JOIN reservation_requests rr ON r.reservation_request_id = rr.id "
            "WHERE g.id = :gift_id "
            "GROUP BY g.id"
        ),
        dict(gift_id=gift_id.hex),
    )
    return result


def test_uow_can_retrieve_a_gift_and_reserve_it(session_factory):
    session = session_factory()
    gift_id = uuid.uuid4()
    insert_gift(session, gift_id, "Teddy Bear", "A soft teddy bear", 1)
    session.commit()
    uow = unit_of_work.SqlAlchemyUnitOfWork(session_factory)

    with uow:
        gift = uow.gifts.get(id=gift_id)
        reservation_request = ReservationRequest(gift_id, "giftgiver", 1)
        gift.reserve(reservation_request)
        uow.commit()

    available = get_available_for_reservation(session, gift_id)
    assert available == 0


def test_rolls_back_uncommitted_work_by_default(session_factory):
    uow = unit_of_work.SqlAlchemyUnitOfWork(session_factory)

    with uow:
        insert_gift(uow.session, uuid.uuid4(), "Teddy Bear", "A soft teddy bear", 1)

    new_session = session_factory()
    rows = list(new_session.execute(text('SELECT * FROM "gifts"')))
    assert rows == []


def test_rolls_back_on_error(session_factory):
    class MyException(Exception):
        pass

    uow = unit_of_work.SqlAlchemyUnitOfWork(session_factory)
    with pytest.raises(MyException), uow:
        insert_gift(uow.session, uuid.uuid4(), "Teddy Bear", "A soft teddy bear", 1)
        raise MyException()

    new_session = session_factory()
    rows = list(new_session.execute(text('SELECT * FROM "gifts"')))
    assert rows == []


def try_to_reserve(gift_id, giftgiver, exceptions):
    reservation = ReservationRequest(gift_id, giftgiver, amount=1)
    try:
        with unit_of_work.SqlAlchemyUnitOfWork() as uow:
            gift = uow.gifts.get(id=gift_id)
            gift.reserve(reservation)
            time.sleep(0.2)
            uow.commit()
    except Exception as e:
        print(traceback.format_exc())
        exceptions.append(e)


def test_concurrent_updates_to_version_are_not_allowed(postgres_session_factory):
    gift_id = uuid.uuid4()
    session = postgres_session_factory()
    insert_gift(session, gift_id, "gift", "description", 10, gift_version=1)
    session.commit()

    giftgiver1, giftgiver2 = random_user_reference(), random_user_reference()
    exceptions = []
    try_to_reserve_gift1 = lambda: try_to_reserve(gift_id, giftgiver1, exceptions)
    try_to_reserve_gift2 = lambda: try_to_reserve(gift_id, giftgiver2, exceptions)
    thread1 = threading.Thread(target=try_to_reserve_gift1)
    thread2 = threading.Thread(target=try_to_reserve_gift2)
    thread1.start()
    thread2.start()
    thread1.join()
    thread2.join()

    [[version]] = session.execute(
        text("SELECT version_number FROM gifts WHERE id=:id"),
        dict(id=gift_id.hex),
    )
    assert version == 2
    assert len(exceptions) == 1
    [exception] = exceptions
    assert "could not serialize access due to concurrent update" in str(exception)

    orders = session.execute(
        text(
            "SELECT reservation_request_id FROM reservations r"
            " JOIN reservation_requests rr ON r.reservation_request_id = rr.id"
            " JOIN gifts g ON r.gift_id = g.id"
            " WHERE r.gift_id=:gift_id"
        ),
        dict(gift_id=gift_id.hex),
    )
    assert orders.rowcount == 1
    with unit_of_work.SqlAlchemyUnitOfWork() as uow:
        uow.session.execute(text("select 1"))
