import random
import string
import uuid

import pytest
import requests

from app import config


def random_user_reference():
    return "".join(random.choices(string.ascii_letters + string.digits, k=10))


def post_to_add_gift(name="Gift", description=None, qty=1):
    url = f"{config.get_api_url()}/gift"
    data = {"name": name, "description": description, "qty": qty}
    response = requests.post(url, json=data)
    return response


def post_to_add_wishlist(title="Wishlist", user_reference=None, gifts=None, giftgivers=None):
    url = f"{config.get_api_url()}/wishlist"
    data = {
        "title": title,
        "user_reference": user_reference or random_user_reference(),
        "gifts": gifts or [],
        "giftgivers": giftgivers or [],
    }
    response = requests.post(url, json=data)
    return response


@pytest.mark.usefixtures("postgres_db")
@pytest.mark.usefixtures("restart_api")
def test_happy_path_returns_201():
    gift_response = post_to_add_gift("gift1", None, 1)
    gift1_id = gift_response.json().get("id")
    gift_response = post_to_add_gift("gift2", None, 1)
    gift2_id = gift_response.json().get("id")

    post_to_add_wishlist("Test Wishlist 1", "recipient", [gift1_id], ["giftgiver"])
    post_to_add_wishlist("Test Wishlist 2", "recipient", [gift2_id], ["giftgiver"])
    post_to_add_wishlist("Test Wishlist 3", "recipient", [gift1_id], ["other giftgiver"])
    data = {"gift": gift1_id, "giftgiver": "giftgiver", "amount": 1}
    url = config.get_api_url()

    r = requests.post(f"{url}/reserve", json=data)

    assert r.status_code == 201
    assert r.json().get("available_for_reservation") == 0


@pytest.mark.usefixtures("postgres_db")
@pytest.mark.usefixtures("restart_api")
def test_unhappy_path_returns_400_and_error():
    data = {"gift": uuid.uuid4().hex, "giftgiver": random_user_reference(), "amount": 1}
    url = config.get_api_url()

    r = requests.post(f"{url}/reserve", json=data)

    assert r.status_code == 400
    assert r.json()["message"].startswith("No wishlist")
