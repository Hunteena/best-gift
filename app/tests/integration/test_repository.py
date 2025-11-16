import uuid

from sqlalchemy import text

from app.adapters.repository import SqlAlchemyRepository
from app.domain.models import Gift, ReservationRequest


def test_repository_can_save_gift(session):
    gift = Gift("gift")

    repo = SqlAlchemyRepository(session)
    repo.add(gift)
    session.commit()

    rows = session.execute(
        text("SELECT id, name, description, qty FROM gifts;")
    ).fetchall()

    assert rows == [(gift.id.hex, gift.name, gift.description, gift.qty)]


def test_repository_can_retrieve_gift_with_reservations(session):
    gift_id = uuid.UUID('e7b8c2f7-9bfd-4f03-9a6b-7ee0ae69b1e0')
    session.execute(
        text("""
        INSERT INTO gifts (id, name, description, qty) VALUES
            (:gift_id, 'Teddy Bear', 'A soft teddy bear', 5);
        """),
        {"gift_id": gift_id.hex}
    )
    session.execute(
        text("""
        INSERT INTO reservation_requests (gift, giftgiver, amount) VALUES
            (:gift_id, 'giftgiver_1', 2);
        """),
        {"gift_id": gift_id.hex}
    )
    session.execute(
        text("""
        INSERT INTO reservations (gift_id, reservation_request_id) VALUES
            (:gift_id, 1);
        """),
        {"gift_id": gift_id.hex}
    )
    session.commit()

    repo = SqlAlchemyRepository(session)
    retrieved = repo.get(gift_id)

    expected = Gift("Teddy Bear", "A soft teddy bear", 5)
    expected.id = gift_id
    assert retrieved == expected
    assert retrieved.name == expected.name
    assert retrieved.description == expected.description
    assert retrieved.qty == expected.qty
    assert retrieved._reservations == {ReservationRequest(gift_id.hex, "giftgiver_1", 2)}
