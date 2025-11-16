from flask import Flask, request
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import config
from app.adapters import orm, repository
from app.domain import models
from app.service_layer import services

orm.start_mappers()
get_session = sessionmaker(bind=create_engine(config.get_postgres_uri()))
app = Flask(__name__)


@app.route("/reserve", methods=["POST"])
def reserve_endpoint():
    session = get_session()
    repo = repository.SqlAlchemyRepository(session)
    reservation_request = models.ReservationRequest(
        request.json["gift"], request.json["giftgiver"], request.json["amount"]
    )

    try:
        services.reserve(reservation_request, repo, session)
    except (models.NotFound, models.NotAvailable) as e:
        return  {"message": str(e)}, 400

    return {"reserved": True}, 201