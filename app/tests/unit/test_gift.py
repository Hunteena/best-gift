from app.domain.models import Gift, ReservationRequest


def test_increments_version_number():
    gift = Gift("gift", 1)
    reservation = ReservationRequest(gift=gift.id, giftgiver="giftgiver", amount=1)
    gift.version_number = 7

    gift.reserve(reservation)

    assert gift.version_number == 8
