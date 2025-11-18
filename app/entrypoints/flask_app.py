from flask import Flask, request
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import config
from app.adapters import orm, repository
from app.domain.models import NotAvailable, NotFound
from app.service_layer import services

orm.start_mappers()
get_session = sessionmaker(bind=create_engine(config.get_postgres_uri()))
app = Flask(__name__)


@app.route("/gift", methods=["POST"])
def add_gift_endpoint():
    session = get_session()
    repo = repository.SqlAlchemyRepository(session)
    data = request.json
    name = data.get("name")
    description = data.get("description")
    qty = data.get("qty")
    if not name:
        return {"message": "Gift name is required"}, 400
    gift_id = services.add_gift(name, description, qty, repo, session)
    return {"id": str(gift_id)}, 201

@app.route("/wishlist", methods=["POST"])
def add_wishlist_endpoint():
    session = get_session()
    repo = repository.SqlAlchemyRepository(session)
    data = request.json
    title = data.get("title") or data.get("name")  # allow both 'title' or 'name'
    user_reference = data.get("user_reference")
    gifts = data.get("gifts")
    giftgivers = data.get("giftgivers")
    if not title or not user_reference:
        return {"message": "Wishlist title and user_reference are required"}, 400
    services.add_wishlist(title, user_reference, gifts, giftgivers, repo, session)
    return {"message": "Wishlist created"}, 201



@app.route("/reserve", methods=["POST"])
def reserve_endpoint():
    session = get_session()
    repo = repository.SqlAlchemyRepository(session)

    try:
        gift = services.reserve(request.json["gift"], request.json["giftgiver"], request.json["amount"], repo, session)
    except (NotFound, NotAvailable) as e:
        return  {"message": str(e)}, 400

    return {"id": gift.id, "name": gift.name, "available": gift.available_for_reservation}, 201