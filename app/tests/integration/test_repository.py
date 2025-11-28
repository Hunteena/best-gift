import uuid

from sqlalchemy import text

from app.adapters.repository import GiftRepository, UserRepository, WishlistRepository
from app.domain.models import Gift, ReservationRequest


def test_repository_can_save_gift(session):
    gift = Gift("gift")

    gifts = GiftRepository(session)
    gifts.add(gift)
    session.commit()

    rows = session.execute(text("SELECT id, name, description, qty FROM gifts;")).fetchall()

    assert rows == [(gift.id.hex, gift.name, gift.description, gift.qty)]


def test_repository_can_retrieve_gift_with_reservations(session):
    gift_id = uuid.UUID("e7b8c2f7-9bfd-4f03-9a6b-7ee0ae69b1e0")
    session.execute(
        text("""
        INSERT INTO gifts (id, name, description, qty) VALUES
            (:gift_id, 'Teddy Bear', 'A soft teddy bear', 5);
        """),
        {"gift_id": gift_id.hex},
    )
    session.execute(
        text("""
        INSERT INTO reservation_requests (gift, giftgiver, amount) VALUES
            (:gift_id, 'giftgiver_1', 2);
        """),
        {"gift_id": gift_id.hex},
    )
    session.execute(
        text("""
        INSERT INTO reservations (gift_id, reservation_request_id) VALUES
            (:gift_id, 1);
        """),
        {"gift_id": gift_id.hex},
    )
    session.commit()

    gifts = GiftRepository(session)
    retrieved = gifts.get(gift_id)

    expected = Gift("Teddy Bear", "A soft teddy bear", 5)
    expected.id = gift_id
    assert retrieved == expected
    assert retrieved.name == expected.name
    assert retrieved.description == expected.description
    assert retrieved.qty == expected.qty
    assert retrieved._reservations == {ReservationRequest(gift_id, "giftgiver_1", 2)}


def test_wishlistrepository_lists_only_wishlists_with_specific_giftgiver(session):
    session.execute(
        text("INSERT INTO users (reference) VALUES (:reference)"),
        [{"reference": "alice"}, {"reference": "bob"}, {"reference": "charlie"}],
    )
    session.commit()

    wishlist1_id = uuid.uuid4()
    wishlist2_id = uuid.uuid4()
    wishlist3_id = uuid.uuid4()

    session.execute(
        text("INSERT INTO wishlists (id, user_reference, title, date) VALUES (:id, :user_reference, :title, :date)"),
        [
            {"id": wishlist1_id.hex, "user_reference": "user1", "title": "wishlist1", "date": "2023-01-01 12:00:00"},
            {"id": wishlist2_id.hex, "user_reference": "user2", "title": "wishlist2", "date": "2023-01-01 12:00:00"},
            {"id": wishlist3_id.hex, "user_reference": "user3", "title": "wishlist3", "date": "2023-01-01 12:00:00"},
        ],
    )

    session.execute(
        text(
            "INSERT INTO wishlist_giftgivers (wishlist_id, giftgiver_reference)" 
            "VALUES (:wishlist_id, :giftgiver_reference)"
        ),
        [
            {"wishlist_id": wishlist1_id.hex, "giftgiver_reference": "alice"},
            {"wishlist_id": wishlist1_id.hex, "giftgiver_reference": "bob"},
            {"wishlist_id": wishlist2_id.hex, "giftgiver_reference": "charlie"},
            {"wishlist_id": wishlist3_id.hex, "giftgiver_reference": "bob"},
        ],
    )
    session.commit()

    repo = WishlistRepository(session)
    wishlists = repo.list("bob")

    wishlist_titles = {w.title for w in wishlists}
    assert wishlist_titles == {"wishlist1", "wishlist3"}


def test_add_single_giftgiver_to_multiple_wishlists(session):
    # Arrange: create user and wishlists directly in DB
    session.execute(text("INSERT INTO users (reference) VALUES (:reference)"), [{"reference": "dave"}])

    wishlist1_id = uuid.uuid4()
    wishlist2_id = uuid.uuid4()
    session.execute(
        text("INSERT INTO wishlists (id, user_reference, title, date) VALUES (:id, :user_reference, :title, :date)"),
        [
            {
                "id": wishlist1_id.hex,
                "user_reference": "owner1",
                "title": "Dave's Birthday",
                "date": "2024-01-01 10:00:00",
            },
            {
                "id": wishlist2_id.hex,
                "user_reference": "owner2",
                "title": "Dave's Christmas",
                "date": "2024-12-24 15:00:00",
            },
        ],
    )
    session.commit()

    # Act: Add the same giftgiver to both wishlists via the ORM relationship
    wishlists = WishlistRepository(session)
    wishlist1 = wishlists.get(wishlist1_id)
    wishlist2 = wishlists.get(wishlist2_id)
    users = UserRepository(session)
    giftgiver = users.get("dave")
    wishlist1.users = {giftgiver}
    wishlist2.users = {giftgiver}
    session.commit()

    # Assert: Ensure dave is in both wishlists' giftgivers
    refreshed1 = wishlists.get(wishlist1_id)
    refreshed2 = wishlists.get(wishlist2_id)
    giftgiver_refs_1 = refreshed1.giftgivers
    giftgiver_refs_2 = refreshed2.giftgivers

    assert "dave" in giftgiver_refs_1
    assert "dave" in giftgiver_refs_2
    assert len(giftgiver_refs_1) == 1
    assert len(giftgiver_refs_2) == 1
