import uuid

import pytest
from sqlalchemy import text

from app.domain.models import ReservationRequest
from app.service_layer import unit_of_work


def insert_gift(session, id: uuid.UUID, name: str, description:str, qty: int):
    session.execute(
        text(
            "INSERT INTO gifts (id, name, description, qty)"
            " VALUES (:id, :name, :description, :qty)"
        ),
        dict(id=id.hex, name=name, description=description, qty=qty),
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
        dict(gift_id=gift_id.hex)
    )
    return result

def test_uow_can_retrieve_a_gift_and_reserve_it(session_factory):
    session = session_factory()
    gift_id = uuid.uuid4()
    insert_gift(session, gift_id, "Teddy Bear", "A soft teddy bear", 1)
    session.commit()
    uow = unit_of_work.SqlAlchemyUnitOfWork(session_factory)

    with uow:
        gift = uow.repo.get(id=gift_id)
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