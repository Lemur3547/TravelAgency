from typing import List, Optional
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import func, and_, or_
from sqlalchemy.orm import Session, aliased, joinedload

from . import models, schemas

def _client_search_query(db: Session, search: Optional[str]):
    query = db.query(models.Client)
    
    if search:
        # 1. Разбираем строку на отдельные слова и убираем лишние пробелы
        words = [word.strip() for word in search.split() if word.strip()]
        
        # Список условий для каждого слова
        word_filters = []
        
        for word in words:
            pattern = f"%{word}%"
            # Для КАЖДОГО слова создаем блок OR (слово должно быть хоть в одном поле)
            word_condition = or_(
                models.Client.last_name.ilike(pattern),
                models.Client.first_name.ilike(pattern),
                models.Client.father_name.ilike(pattern),
                models.Client.phone.ilike(pattern),
                models.Client.email.ilike(pattern),
                models.Client.passport_number.ilike(pattern),
                models.Client.foreign_passport_number.ilike(pattern),
            )
            word_filters.append(word_condition)
        
        # 2. Объединяем условия через AND (все слова должны совпасть)
        if word_filters:
            query = query.filter(and_(*word_filters))
            
    return query

def get_clients(
    db: Session,
    offset: int = 0,
    limit: int = 100,
    search: Optional[str] = None,
) -> List[models.Client]:
    return (
        _client_search_query(db, search)
        .order_by(models.Client.id)
        .offset(offset)
        .limit(limit)
        .all()
    )


def count_clients(db: Session, search: Optional[str] = None) -> int:
    return _client_search_query(db, search).with_entities(func.count(models.Client.id)).scalar() or 0


def get_client(db: Session, client_id: int) -> Optional[models.Client]:
    return db.query(models.Client).filter(models.Client.id == client_id).first()


def create_client(db: Session, client: schemas.ClientCreate) -> models.Client:
    db_client = models.Client(**client.model_dump())
    db.add(db_client)
    db.commit()
    db.refresh(db_client)
    return db_client


def update_client(
    db: Session,
    db_client: models.Client,
    client_update: schemas.ClientUpdate,
) -> models.Client:
    update_data = client_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_client, field, value)
    db.commit()
    db.refresh(db_client)
    return db_client


def delete_client(db: Session, db_client: models.Client) -> None:
    db.delete(db_client)
    db.commit()


def _tour_operator_search_query(db: Session, search: Optional[str]):
    query = db.query(models.TourOperator)

    if search:
        words = [word.strip() for word in search.split() if word.strip()]
        word_filters = []

        for word in words:
            pattern = f"%{word}%"
            word_filters.append(
                or_(
                    models.TourOperator.name.ilike(pattern),
                    models.TourOperator.legal_name.ilike(pattern),
                    models.TourOperator.inn.ilike(pattern),
                    models.TourOperator.address.ilike(pattern),
                    models.TourOperator.phone.ilike(pattern),
                    models.TourOperator.email.ilike(pattern),
                    models.TourOperator.website.ilike(pattern),
                )
            )

        if word_filters:
            query = query.filter(and_(*word_filters))

    return query


def get_tour_operators(
    db: Session,
    search: Optional[str] = None,
) -> List[models.TourOperator]:
    return (
        _tour_operator_search_query(db, search)
        .order_by(models.TourOperator.is_active.desc(), models.TourOperator.id)
        .all()
    )


def get_tour_operator(db: Session, tour_operator_id: int) -> Optional[models.TourOperator]:
    return (
        db.query(models.TourOperator)
        .filter(models.TourOperator.id == tour_operator_id)
        .first()
    )


def create_tour_operator(
    db: Session,
    tour_operator: schemas.TourOperatorCreate,
) -> models.TourOperator:
    db_tour_operator = models.TourOperator(**tour_operator.model_dump())
    db.add(db_tour_operator)
    db.commit()
    db.refresh(db_tour_operator)
    return db_tour_operator


def update_tour_operator(
    db: Session,
    db_tour_operator: models.TourOperator,
    tour_operator_update: schemas.TourOperatorUpdate,
) -> models.TourOperator:
    update_data = tour_operator_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_tour_operator, field, value)
    db.commit()
    db.refresh(db_tour_operator)
    return db_tour_operator


def delete_tour_operator(db: Session, db_tour_operator: models.TourOperator) -> None:
    db.delete(db_tour_operator)
    db.commit()


def get_destinations(
    db: Session,
    search: Optional[str] = None,
    limit: Optional[int] = None,
) -> List[models.Destination]:
    query = (
        db.query(models.Destination)
        .order_by(
            models.Destination.country_id,
            models.Destination.name,
            models.Destination.id,
        )
    )
    if search:
        query = query.filter(models.Destination.name.ilike(f"%{search}%"))
    if limit is not None:
        query = query.limit(limit)
    return query.all()


def get_countries(
    db: Session,
    search: Optional[str] = None,
    limit: Optional[int] = None,
) -> List[models.Country]:
    query = db.query(models.Country).order_by(models.Country.name, models.Country.id)
    if search:
        query = query.filter(models.Country.name.ilike(f"%{search}%"))
    if limit is not None:
        query = query.limit(limit)
    return query.all()


def get_destinations_by_country_slug(
    db: Session,
    country_slug: str,
) -> List[models.Destination]:
    return (
        db.query(models.Destination)
        .join(models.Country)
        .filter(
            models.Country.slug == country_slug,
        )
        .order_by(models.Destination.name, models.Destination.id)
        .all()
    )


def get_child_destinations(
    db: Session,
    country_slug: str,
    destination_slug: str,
) -> List[models.Destination]:
    parent = aliased(models.Destination)
    return (
        db.query(models.Destination)
        .join(models.Country, models.Destination.country_id == models.Country.id)
        .join(parent, models.Destination.parent_id == parent.id)
        .filter(
            models.Country.slug == country_slug,
            parent.slug == destination_slug,
            parent.country_id == models.Country.id,
        )
        .order_by(models.Destination.name, models.Destination.id)
        .all()
    )


def create_country(db: Session, country: schemas.CountryCreate) -> models.Country:
    db_country = models.Country(**country.model_dump())
    db.add(db_country)
    db.commit()
    db.refresh(db_country)
    return db_country


def create_destination(
    db: Session,
    destination: schemas.DestinationCreate,
) -> models.Destination:
    db_destination = models.Destination(**destination.model_dump())
    db.add(db_destination)
    db.commit()
    db.refresh(db_destination)
    return db_destination


def get_departure_cities(
    db: Session,
    search: Optional[str] = None,
    limit: Optional[int] = None,
) -> List[models.DepartureCity]:
    query = db.query(models.DepartureCity).order_by(
        models.DepartureCity.name, models.DepartureCity.id
    )
    if search:
        query = query.filter(models.DepartureCity.name.ilike(f"%{search}%"))
    if limit is not None:
        query = query.limit(limit)
    return query.all()


def create_departure_city(
    db: Session,
    departure_city: schemas.DepartureCityCreate,
) -> models.DepartureCity:
    db_departure_city = models.DepartureCity(**departure_city.model_dump())
    db.add(db_departure_city)
    db.commit()
    db.refresh(db_departure_city)
    return db_departure_city


def _tour_prices(client_price: Decimal, commission_percent: Decimal) -> tuple[Decimal, Decimal]:
    commission = (client_price * commission_percent / Decimal("100")).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    return (client_price - commission).quantize(Decimal("0.01")), commission


def get_tours(
    db: Session,
    search: Optional[str] = None,
    destination_id: Optional[int] = None,
    departure_city_id: Optional[int] = None,
    min_price: Optional[Decimal] = None,
    max_price: Optional[Decimal] = None,
    is_available: Optional[bool] = None,
    sort_by: str = "date",
    sort_order: str = "asc",
) -> List[models.Tour]:
    query = (
        db.query(models.Tour)
        .join(models.Destination, models.Tour.destination_id == models.Destination.id)
        .join(models.Country, models.Destination.country_id == models.Country.id)
        .join(
            models.DepartureCity,
            models.Tour.departure_city_id == models.DepartureCity.id,
        )
    )

    if search:
        words = [word for word in search.split() if word]
        for word in words:
            pattern = f"%{word}%"
            query = query.filter(
                or_(
                    models.Tour.title.ilike(pattern),
                    models.Tour.hotel_name.ilike(pattern),
                    models.Tour.description.ilike(pattern),
                    models.Destination.name.ilike(pattern),
                    models.Country.name.ilike(pattern),
                    models.DepartureCity.name.ilike(pattern),
                )
            )
    if destination_id is not None:
        query = query.filter(models.Tour.destination_id == destination_id)
    if departure_city_id is not None:
        query = query.filter(models.Tour.departure_city_id == departure_city_id)
    if min_price is not None:
        query = query.filter(models.Tour.client_price >= min_price)
    if max_price is not None:
        query = query.filter(models.Tour.client_price <= max_price)
    if is_available is not None:
        query = query.filter(models.Tour.is_available == is_available)

    sort_columns = {
        "date": models.Tour.start_date,
        "price": models.Tour.client_price,
        "title": models.Tour.title,
    }
    sort_column = sort_columns[sort_by]
    sort_column = sort_column.asc() if sort_order == "asc" else sort_column.desc()
    return query.order_by(sort_column, models.Tour.id).all()


def get_tour(db: Session, tour_id: int) -> Optional[models.Tour]:
    return db.query(models.Tour).filter(models.Tour.id == tour_id).first()


def create_tour(db: Session, tour: schemas.TourCreate) -> models.Tour:
    data = tour.model_dump()
    data["agency_price"], data["agency_commission"] = _tour_prices(
        data["client_price"], data["commission_percent"]
    )
    db_tour = models.Tour(**data)
    db.add(db_tour)
    db.commit()
    db.refresh(db_tour)
    return db_tour


def update_tour(
    db: Session,
    db_tour: models.Tour,
    tour_update: schemas.TourUpdate,
) -> models.Tour:
    update_data = tour_update.model_dump(exclude_unset=True)
    client_price = update_data.get("client_price", db_tour.client_price)
    commission_percent = update_data.get(
        "commission_percent", db_tour.commission_percent
    )
    update_data["agency_price"], update_data["agency_commission"] = _tour_prices(
        client_price, commission_percent
    )
    for field, value in update_data.items():
        setattr(db_tour, field, value)
    db.commit()
    db.refresh(db_tour)
    return db_tour


def delete_tour(db: Session, db_tour: models.Tour) -> None:
    db.delete(db_tour)
    db.commit()


def _attach_request_direction_names(
    db: Session,
    requests: List[models.ClientRequest],
) -> List[models.ClientRequest]:
    country_ids = {
        item["id"]
        for request in requests
        for item in request.desired_direction
        if item["kind"] == "country"
    }
    destination_ids = {
        item["id"]
        for request in requests
        for item in request.desired_direction
        if item["kind"] == "destination"
    }
    country_names = dict(
        db.query(models.Country.id, models.Country.name)
        .filter(models.Country.id.in_(country_ids))
        .all()
    ) if country_ids else {}
    parent = aliased(models.Destination)
    destination_rows = (
        db.query(
            models.Destination.id,
            models.Destination.name,
            models.Country.name,
            parent.name,
        )
        .join(models.Country, models.Destination.country_id == models.Country.id)
        .outerjoin(parent, models.Destination.parent_id == parent.id)
        .filter(models.Destination.id.in_(destination_ids))
        .all()
    ) if destination_ids else []
    destination_names = {
        destination_id: ", ".join(filter(None, (name, parent_name or country_name)))
        for destination_id, name, country_name, parent_name in destination_rows
    }

    for request in requests:
        request.desired_direction_names = [
            country_names.get(item["id"], "Страна не найдена")
            if item["kind"] == "country"
            else destination_names.get(item["id"], "Направление не найдено")
            for item in request.desired_direction
        ]
    return requests


def get_client_requests(db: Session) -> List[models.ClientRequest]:
    requests = (
        db.query(models.ClientRequest)
        .options(
            joinedload(models.ClientRequest.client),
            joinedload(models.ClientRequest.employee),
            joinedload(models.ClientRequest.departure),
        )
        .order_by(models.ClientRequest.created_at.desc(), models.ClientRequest.id.desc())
        .all()
    )
    return _attach_request_direction_names(db, requests)


def get_client_request(
    db: Session,
    request_id: int,
) -> Optional[models.ClientRequest]:
    request = (
        db.query(models.ClientRequest)
        .options(
            joinedload(models.ClientRequest.client),
            joinedload(models.ClientRequest.employee),
            joinedload(models.ClientRequest.departure),
        )
        .filter(models.ClientRequest.id == request_id)
        .first()
    )
    return _attach_request_direction_names(db, [request])[0] if request else None


def create_client_request(
    db: Session,
    client_request: schemas.ClientRequestCreate,
    employee_id: int,
) -> models.ClientRequest:
    data = client_request.model_dump()
    data["desired_direction"] = [
        item.model_dump() for item in client_request.desired_direction
    ]
    db_request = models.ClientRequest(**data, employee_id=employee_id)
    db.add(db_request)
    db.commit()
    return get_client_request(db, db_request.id)


def update_client_request(
    db: Session,
    db_request: models.ClientRequest,
    client_request: schemas.ClientRequestUpdate,
) -> models.ClientRequest:
    data = client_request.model_dump()
    data["desired_direction"] = [
        item.model_dump() for item in client_request.desired_direction
    ]
    for field, value in data.items():
        setattr(db_request, field, value)
    db.commit()
    return get_client_request(db, db_request.id)


def delete_client_request(db: Session, db_request: models.ClientRequest) -> None:
    db.delete(db_request)
    db.commit()


def get_orders(db: Session) -> List[models.Order]:
    return (
        db.query(models.Order)
        .options(
            joinedload(models.Order.client),
            joinedload(models.Order.employee),
            joinedload(models.Order.tour),
        )
        .order_by(models.Order.created_at.desc(), models.Order.id.desc())
        .all()
    )


def get_order(db: Session, order_id: int) -> Optional[models.Order]:
    return (
        db.query(models.Order)
        .options(
            joinedload(models.Order.client),
            joinedload(models.Order.employee),
            joinedload(models.Order.tour),
        )
        .filter(models.Order.id == order_id)
        .first()
    )


def create_order(
    db: Session,
    order: schemas.OrderCreate,
    employee_id: int,
) -> models.Order:
    tour = db.get(models.Tour, order.tour_id)
    if tour is None:
        raise ValueError("Тур не найден")

    db_order = models.Order(
        request_id=order.request_id,
        client_id=order.client_id,
        employee_id=employee_id,
        tour_id=tour.id,
        client_price=tour.client_price,
        commission_percent=tour.commission_percent,
        agency_price=tour.agency_price,
        agency_commission=tour.agency_commission,
        note=order.note or None,
    )
    db.add(db_order)
    db.commit()
    db.refresh(db_order)
    return db_order


def update_order(
    db: Session,
    db_order: models.Order,
    order_update: schemas.OrderUpdate,
) -> models.Order:
    update_data = order_update.model_dump(exclude_unset=True)
    tour_id = update_data.get("tour_id", db_order.tour_id)
    if tour_id != db_order.tour_id:
        tour = db.get(models.Tour, tour_id)
        if tour is None:
            raise ValueError("Тур не найден")
        db_order.client_price = tour.client_price
        db_order.commission_percent = tour.commission_percent
        db_order.agency_price = tour.agency_price
        db_order.agency_commission = tour.agency_commission

    for field, value in update_data.items():
        setattr(db_order, field, value)
    db.commit()
    return get_order(db, db_order.id)


def delete_order(db: Session, db_order: models.Order) -> None:
    db.delete(db_order)
    db.commit()
