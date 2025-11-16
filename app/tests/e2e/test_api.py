import random
import string
import uuid

import pytest
import requests

from app import config


def random_user_reference():
    return ''.join(random.choices(string.ascii_letters + string.digits, k=10))

@pytest.mark.usefixtures("restart_api")
def test_happy_path_returns_201(add_data):
    gift_uuid = str(uuid.uuid4())
    add_data(
        {
            "gifts": [
                {"id": gift_uuid, "name": "Teddy Bear", "description": "A fluffy teddy bear", "qty": 1},
            ],
            "users": [
                {"reference": "recipient"},
                {"reference": "giftgiver"}
            ],
            "wishlists": [
                {
                    "id": str(uuid.uuid4()),
                    "name": "Test Wishlist",
                    "user_reference": "recipient",
                    "gifts": [gift_uuid],
                    "giftgivers": ["giftgiver"]
                }
            ],
        }
    ),
    data = {"gift": gift_uuid, "giftgiver": "giftgiver", "amount": 1}
    url = config.get_api_url()

    r = requests.post(f"{url}/reserve", json=data)

    assert r.status_code == 201


@pytest.mark.usefixtures("restart_api")
def test_unhappy_path_returns_400_and_error():
    data = {"gift": uuid.uuid4().hex, "giftgiver": random_user_reference(), "amount": 1}
    url = config.get_api_url()

    r = requests.post(f"{url}/reserve", json=data)

    assert r.status_code == 400
    assert r.json()["message"].startswith("No wishlist")
