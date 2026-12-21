"""Populate the TravelAgency database with demo data."""

from __future__ import annotations

import argparse
import os
import random
import sys
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, TypedDict

from sqlalchemy.orm import Session

from app.reference_data import COUNTRY_DATA, DEPARTURE_CITIES, ensure_reference_data


BACKEND_DIR = Path(__file__).resolve().parent
PASSWORD = "123123123123"


class DirectorData(TypedDict):
    last_name: str
    first_name: str
    father_name: str
    passport_number: str
    phone: str
    email: str
    created_at: datetime


DIRECTOR_DATA: DirectorData = {
    "last_name": "Галиханов",
    "first_name": "Эммануил",
    "father_name": "Рафаилович",
    "passport_number": "6526579929",
    "phone": "+79089229159",
    "email": "emikgal2507@gmail.com",
    "created_at": datetime(2026, 9, 1, tzinfo=timezone.utc),
}

ROLE_DATA = (
    ("Менеджер по работе с клиентами", "client_manager"),
    ("Менеджер по турпродукту", "product_manager"),
    ("Администратор", "admin"),
    ("Директор", "director"),
)

EMPLOYEE_ROLES = (
    ("director", False),
    ("admin", False),
    ("product_manager", False),
    ("product_manager", False),
    ("client_manager", False),
    ("client_manager", False),
    ("client_manager", False),
    ("product_manager", True),
    ("client_manager", True),
)

# Company brands and official websites; remaining contact details are demo values.
TOUR_OPERATORS = (
    ("PEGAS Touristik", "ООО «Пегас Туристик»", "770400001", "pegast.ru"),
    ("Coral Travel", "ООО «Корал Тревел»", "770400002", "coral.ru"),
    ("ANEX Tour", "ООО «Анекс Туризм»", "770400003", "anextour.com"),
    ("FUN&SUN", "ООО «ТТ-Трэвел»", "770400004", "fstravel.com"),
    ("Библио-Глобус", "ООО «Библио-Глобус»", "770400005", "bgoperator.ru"),
    ("Интурист", "ООО «Туроператор Интурист»", "770400006", "intourist.ru"),
    ("PAC Group", "ООО «ПАКС»", "770400007", "pac.ru"),
    ("Русский Экспресс", "ООО «Русский Экспресс»", "770400008", "r-express.ru"),
    ("Space Travel", "ООО «Спейс Тревел»", "770400009", "space-travel.ru"),
    ("TEZ TOUR", "ООО «Тез Тур»", "770400010", "tez-tour.com"),
)

MALE_FIRST_NAMES = (
    "Александр", "Андрей", "Артём", "Владимир", "Даниил", "Дмитрий",
    "Евгений", "Иван", "Кирилл", "Максим", "Михаил", "Никита", "Павел",
    "Роман", "Сергей", "Тимур", "Юрий",
)
FEMALE_FIRST_NAMES = (
    "Анастасия", "Анна", "Виктория", "Дарья", "Екатерина", "Елена",
    "Ирина", "Мария", "Наталья", "Ольга", "Полина", "Светлана",
    "Татьяна", "Юлия", "София",
)
SURNAME_PAIRS = (
    ("Алексеев", "Алексеева"), ("Андреев", "Андреева"),
    ("Белов", "Белова"), ("Васильев", "Васильева"),
    ("Волков", "Волкова"), ("Голубев", "Голубева"),
    ("Дмитриев", "Дмитриева"), ("Егоров", "Егорова"),
    ("Жуков", "Жукова"), ("Зайцев", "Зайцева"),
    ("Иванов", "Иванова"), ("Козлов", "Козлова"),
    ("Кузнецов", "Кузнецова"), ("Лебедев", "Лебедева"),
    ("Макаров", "Макарова"), ("Морозов", "Морозова"),
    ("Николаев", "Николаева"), ("Орлов", "Орлова"),
    ("Павлов", "Павлова"), ("Петров", "Петрова"),
    ("Семёнов", "Семёнова"), ("Смирнов", "Смирнова"),
    ("Соколов", "Соколова"), ("Фёдоров", "Фёдорова"),
    ("Яковлев", "Яковлева"),
)
PATRONYMIC_PAIRS = (
    ("Александрович", "Александровна"), ("Алексеевич", "Алексеевна"),
    ("Андреевич", "Андреевна"), ("Борисович", "Борисовна"),
    ("Васильевич", "Васильевна"), ("Викторович", "Викторовна"),
    ("Владимирович", "Владимировна"), ("Геннадьевич", "Геннадьевна"),
    ("Григорьевич", "Григорьевна"), ("Дмитриевич", "Дмитриевна"),
    ("Евгеньевич", "Евгеньевна"), ("Иванович", "Ивановна"),
    ("Михайлович", "Михайловна"), ("Николаевич", "Николаевна"),
    ("Сергеевич", "Сергеевна"),
)
EMAIL_DOMAINS = (
    "gmail.com", "yandex.ru", "mail.ru", "outlook.com", "yahoo.com",
    "rambler.ru", "bk.ru", "inbox.ru", "list.ru",
)
TRANSLITERATION = str.maketrans({
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e",
    "ё": "e", "ж": "zh", "з": "z", "и": "i", "й": "y", "к": "k",
    "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r",
    "с": "s", "т": "t", "у": "u", "ф": "f", "х": "kh", "ц": "ts",
    "ч": "ch", "ш": "sh", "щ": "shch", "ъ": "", "ы": "y", "ь": "",
    "э": "e", "ю": "yu", "я": "ya",
})

UNORDERED_REQUEST_STATUSES = ("Новая", "В работе", "Отменена")
ORDER_STATUSES = ("Новый", "В работе", "Подтверждён", "Завершён", "Отменён")
MEAL_TYPES = ("Завтрак", "Полупансион", "Полный пансион", "Все включено", "Без питания")
HOTELS = (
    "Sunrise Resort",
    "Blue Bay Hotel",
    "Palm Garden",
    "Seaside Palace",
    "Golden Coast",
    "City View Hotel",
    "Azure Beach Resort",
    "Royal Garden",
)
ROOM_TYPES = ("Стандарт", "Делюкс", "Семейный", "Люкс")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Apply database migrations and populate a demo TravelAgency dataset."
    )
    parser.add_argument(
        "--database-url",
        help="SQLAlchemy URL; overrides DATABASE_URL from the environment/.env file.",
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Delete all rows in the application's data tables before seeding.",
    )
    return parser.parse_args()


def inn_checksum(first_nine_digits: str) -> str:
    weights = (2, 4, 10, 3, 5, 9, 4, 6, 8)
    checksum = sum(int(digit) * weight for digit, weight in zip(first_nine_digits, weights))
    return str(checksum % 11 % 10)


def clear_data(session: Session, models: ModuleType) -> None:
    session.query(models.EmployeeRefreshSession).delete(synchronize_session=False)
    session.query(models.Order).delete(synchronize_session=False)
    session.query(models.ClientRequest).delete(synchronize_session=False)
    session.query(models.Tour).delete(synchronize_session=False)
    session.query(models.Employee).delete(synchronize_session=False)
    session.query(models.Destination).update(
        {models.Destination.parent_id: None}, synchronize_session=False
    )
    session.query(models.Destination).delete(synchronize_session=False)
    session.query(models.DepartureCity).delete(synchronize_session=False)
    session.query(models.TourOperator).delete(synchronize_session=False)
    session.query(models.Country).delete(synchronize_session=False)
    session.query(models.Client).delete(synchronize_session=False)
    session.query(models.Role).delete(synchronize_session=False)


def ensure_database_is_empty(session: Session, models: ModuleType) -> None:
    managed_models = (
        models.EmployeeRefreshSession,
        models.Order,
        models.ClientRequest,
        models.Tour,
        models.Employee,
        models.Destination,
        models.DepartureCity,
        models.TourOperator,
        models.Country,
        models.Client,
    )
    populated = [
        model.__tablename__
        for model in managed_models
        if session.query(model).limit(1).first() is not None
    ]
    if populated:
        tables = ", ".join(populated)
        raise RuntimeError(
            f"Database already contains data in: {tables}. "
            "Use --reset to replace the application's dataset."
        )


def create_employees(
    session: Session,
    models: ModuleType,
    hash_password: Callable[[str], str],
) -> tuple[list[Any], list[Any]]:
    roles_by_slug = {role.slug: role for role in session.query(models.Role).all()}
    for name, slug in ROLE_DATA:
        role = roles_by_slug.get(slug)
        if role is None:
            role = models.Role(name=name, slug=slug)
            session.add(role)
            roles_by_slug[slug] = role
        else:
            role.name = name
    session.flush()

    rng = random.SystemRandom()
    today = date.today()
    used_names: set[tuple[str, str, str]] = set()
    used_logins: set[str] = set()
    used_phones: set[str] = set()
    used_passports: set[str] = set()
    used_emails: set[str] = set()
    employees = []
    for slug, blocked in EMPLOYEE_ROLES:
        if slug == "director":
            director = DIRECTOR_DATA
            login = (
                f"{transliterate(director['last_name'])}."
                f"{transliterate(director['first_name'])[0].upper()}"
                f"{transliterate(director['father_name'])[0].upper()}"
            )
            used_names.add(
                (director["last_name"], director["first_name"], director["father_name"])
            )
            used_logins.add(login)
            used_phones.add(director["phone"])
            used_passports.add(director["passport_number"])
            used_emails.add(director["email"])
            employee = models.Employee(
                last_name=director["last_name"],
                first_name=director["first_name"],
                father_name=director["father_name"],
                passport_number=director["passport_number"],
                login=login,
                password=hash_password(PASSWORD),
                email=director["email"],
                phone=director["phone"],
                role=roles_by_slug[slug],
                created_at=director["created_at"],
                updated_at=director["created_at"],
                is_activated=True,
                is_blocked=blocked,
            )
        else:
            while True:
                last_name, first_name, father_name = random_person(rng, used_names)
                login = (
                    f"{transliterate(last_name)}."
                    f"{transliterate(first_name)[0].upper()}"
                    f"{transliterate(father_name)[0].upper()}"
                )
                if login not in used_logins:
                    used_logins.add(login)
                    break

            registered_at = random_registration_datetime(rng)
            employee = models.Employee(
                last_name=last_name,
                first_name=first_name,
                father_name=father_name,
                passport_number=random_passport_number(
                    rng,
                    used_passports,
                    max(0, today.year - 40),
                    today.year,
                ),
                login=login,
                password=hash_password(PASSWORD),
                email=random_email(
                    rng,
                    transliterate(first_name),
                    transliterate(last_name),
                    used_emails,
                ),
                phone=random_phone(rng, used_phones),
                role=roles_by_slug[slug],
                created_at=registered_at,
                updated_at=registered_at,
                is_activated=True,
                is_blocked=blocked,
            )
        session.add(employee)
        employees.append(employee)
    session.flush()
    client_managers = [
        employee
        for employee in employees
        if employee.role.slug == "client_manager" and not employee.is_blocked
    ]
    return employees, client_managers


def shift_year(value: date, years: int) -> date:
    target_year = value.year + years
    try:
        return value.replace(year=target_year)
    except ValueError:
        return value.replace(year=target_year, day=28)


def random_date(rng: random.Random, start: date, end: date) -> date:
    return start + timedelta(days=rng.randrange((end - start).days + 1))


def transliterate(value: str) -> str:
    return value.lower().translate(TRANSLITERATION).title()


def random_person(
    rng: random.Random,
    used_names: set[tuple[str, str, str]],
) -> tuple[str, str, str]:
    while True:
        female = bool(rng.randrange(2))
        first_name = rng.choice(FEMALE_FIRST_NAMES if female else MALE_FIRST_NAMES)
        surname_pair = rng.choice(SURNAME_PAIRS)
        patronymic_pair = rng.choice(PATRONYMIC_PAIRS)
        last_name = surname_pair[1 if female else 0]
        father_name = patronymic_pair[1 if female else 0]
        identity = (last_name, first_name, father_name)
        if identity not in used_names:
            used_names.add(identity)
            return identity


def random_phone(rng: random.Random, used_phones: set[str]) -> str:
    while True:
        phone = f"+79{rng.randrange(1_000_000_000):09d}"
        if phone not in used_phones:
            used_phones.add(phone)
            return phone


def random_email(
    rng: random.Random,
    latin_first_name: str,
    latin_last_name: str,
    used_emails: set[str],
) -> str:
    while True:
        email = (
            f"{latin_first_name.lower()}.{latin_last_name.lower()}"
            f"{rng.randrange(10_000, 1_000_000)}@{rng.choice(EMAIL_DOMAINS)}"
        )
        if email not in used_emails:
            used_emails.add(email)
            return email


def random_passport_number(
    rng: random.Random,
    used_passports: set[str],
    earliest_issue_year: int,
    latest_issue_year: int,
) -> str:
    while True:
        issue_year = rng.randint(earliest_issue_year, latest_issue_year)
        passport_number = (
            f"{rng.randint(1, 99):02d}{issue_year % 100:02d}"
            f"{rng.randrange(1_000_000):06d}"
        )
        if passport_number not in used_passports:
            used_passports.add(passport_number)
            return passport_number


def random_foreign_passport_number(
    rng: random.Random,
    used_passports: set[str],
) -> str:
    while True:
        passport_number = f"{rng.randrange(100_000_000, 1_000_000_000):09d}"
        if passport_number not in used_passports:
            used_passports.add(passport_number)
            return passport_number


def random_registration_datetime(rng: random.Random) -> datetime:
    now = datetime.now(timezone.utc)
    oldest_date = shift_year(now.date(), -3)
    earliest = datetime.combine(oldest_date, datetime.min.time(), tzinfo=timezone.utc)
    seconds_in_range = int((now - earliest).total_seconds())
    return earliest + timedelta(seconds=rng.randrange(seconds_in_range + 1))


def create_clients(session: Session, models: ModuleType) -> list[Any]:
    rng = random.SystemRandom()
    today = date.today()
    oldest_birth_date = shift_year(today, -80)
    youngest_birth_date = shift_year(today, -14)
    latest_passport_expiry = shift_year(today, 10)
    used_names: set[tuple[str, str, str]] = set()
    used_phones: set[str] = set()
    used_passports: set[str] = set()
    used_foreign_passports: set[str] = set()
    used_emails: set[str] = set()
    clients = []

    for _ in range(75):
        last_name, first_name, father_name = random_person(rng, used_names)

        birth_date = random_date(rng, oldest_birth_date, today)
        latin_first_name = transliterate(first_name)
        latin_last_name = transliterate(last_name)
        phone = random_phone(rng, used_phones)
        email = random_email(rng, latin_first_name, latin_last_name, used_emails)

        client = models.Client(
            last_name=last_name,
            first_name=first_name,
            father_name=father_name,
            phone=phone,
            email=email,
            birth_date=birth_date,
        )

        if birth_date <= youngest_birth_date and rng.random() < 0.75:
            client.passport_number = random_passport_number(
                rng,
                used_passports,
                shift_year(birth_date, 14).year,
                today.year,
            )

        if rng.random() < 0.6:
            client.foreign_passport_number = random_foreign_passport_number(
                rng, used_foreign_passports
            )
            client.latin_first_name = latin_first_name
            client.latin_last_name = latin_last_name
            client.foreign_passport_expire_date = random_date(
                rng, today + timedelta(days=1), latest_passport_expiry
            )

        session.add(client)
        clients.append(client)

    session.flush()
    return clients


def create_reference_data(
    session: Session, models: ModuleType
) -> tuple[list[Any], list[Any], list[Any], list[Any]]:
    countries, destinations, departure_cities = ensure_reference_data(session, models)

    operators = []
    for index, (name, legal_name, inn_prefix, website) in enumerate(TOUR_OPERATORS):
        inn = inn_prefix[:9] + inn_checksum(inn_prefix[:9])
        domain = website
        operator = models.TourOperator(
            name=name,
            legal_name=legal_name,
            inn=inn,
            address="Москва, Россия",
            phone=f"+7495{7000000 + index:07d}",
            email=f"info@{domain}",
            website=f"https://www.{domain}",
            is_active=True,
        )
        session.add(operator)
        operators.append(operator)
    session.flush()

    return countries, destinations, departure_cities, operators


def create_tours(
    session: Session,
    models: ModuleType,
    destinations: list[Any],
    departure_cities: list[Any],
    operators: list[Any],
) -> list[Any]:
    today = date.today()
    tours = []
    for index in range(50):
        client_price = Decimal(65000 + (index % 17) * 7800 + index * 125).quantize(
            Decimal("0.01")
        )
        commission_percent = Decimal(8 + index % 8).quantize(Decimal("0.01"))
        commission = (client_price * commission_percent / Decimal("100")).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        destination = destinations[index % len(destinations)]
        hotel_name = HOTELS[index % len(HOTELS)]
        tour = models.Tour(
            operator_id=operators[index % len(operators)].id,
            title=f"{hotel_name} — {destination.name}",
            destination_id=destination.id,
            departure_city_id=departure_cities[index % len(departure_cities)].id,
            hotel_name=hotel_name,
            room_type=ROOM_TYPES[index % len(ROOM_TYPES)],
            meal_type=MEAL_TYPES[index % len(MEAL_TYPES)],
            start_date=today + timedelta(days=30 + index * 5),
            nights=7 + index % 8,
            tourists=1 + index % 4,
            description=f"Тестовый пакетный тур №{index + 1}.",
            is_available=index < 40,
            client_price=client_price,
            commission_percent=commission_percent,
            agency_price=client_price - commission,
            agency_commission=commission,
        )
        session.add(tour)
        tours.append(tour)
    session.flush()
    return tours


def create_requests(
    session: Session,
    models: ModuleType,
    clients: list[Any],
    client_managers: list[Any],
    countries: list[Any],
    destinations: list[Any],
    departure_cities: list[Any],
    tours: list[Any],
) -> list[Any]:
    requests = []
    for index in range(60):
        tour = tours[index % len(tours)]
        client = clients[index % len(clients)]
        destination = destinations[index % len(destinations)]
        start_date = tour.start_date
        desired_direction: list[dict[str, Any]]
        if index < 40 or index % 3:
            desired_direction = [{"kind": "destination", "id": tour.destination_id}]
        else:
            country = next(
                country
                for country in countries
                if country.id == destination.country_id
            )
            desired_direction = [{"kind": "country", "id": country.id}]

        price = Decimal(tour.client_price)
        request = models.ClientRequest(
            client_id=client.id,
            employee_id=client_managers[index % len(client_managers)].id,
            departure_city_id=departure_cities[index % len(departure_cities)].id,
            desired_direction=desired_direction,
            desired_start_date=start_date if index % 4 != 0 else None,
            desired_end_date=(
                start_date + timedelta(days=30) if index % 4 != 0 else None
            ),
            min_nights=5 if index % 3 != 0 else None,
            max_nights=14 if index % 3 != 0 else None,
            tourists=1 + index % 5,
            min_budget=(price - Decimal("15000")).quantize(Decimal("0.01"))
            if index % 2 == 0
            else None,
            max_budget=(price + Decimal("20000")).quantize(Decimal("0.01"))
            if index % 2 == 0
            else None,
            wishes=(
                None
                if index % 4 == 0
                else ("Нужен трансфер" if index % 2 else "Рядом с морем")
            ),
            status=(
                "Отменена"
                if index < 40 and ORDER_STATUSES[index % len(ORDER_STATUSES)] == "Отменён"
                else "Оформлена"
                if index < 40
                else UNORDERED_REQUEST_STATUSES[index % len(UNORDERED_REQUEST_STATUSES)]
            ),
        )
        session.add(request)
        requests.append(request)
    session.flush()
    return requests


def create_orders(
    session: Session,
    models: ModuleType,
    requests: list[Any],
    client_managers: list[Any],
    tours: list[Any],
) -> list[Any]:
    orders = []
    for index in range(40):
        request = requests[index]
        tour = tours[index]
        if not any(
            item.get("kind") == "destination" and item.get("id") == tour.destination_id
            for item in request.desired_direction
        ):
            raise RuntimeError(f"Request {request.id} does not match tour {tour.id}.")
        order = models.Order(
            request_id=request.id,
            client_id=request.client_id,
            employee_id=client_managers[index % len(client_managers)].id,
            tour_id=tour.id,
            client_price=tour.client_price,
            commission_percent=tour.commission_percent,
            agency_price=tour.agency_price,
            agency_commission=tour.agency_commission,
            status=ORDER_STATUSES[index % len(ORDER_STATUSES)],
            payment_status={
                "Новый": "Не оплачено",
                "В работе": "Частично оплачено",
                "Подтверждён": "Оплачено",
                "Завершён": "Оплачено",
                "Отменён": "Возврат",
            }[ORDER_STATUSES[index % len(ORDER_STATUSES)]],
            note=None if index % 3 == 0 else f"Тестовый комментарий к заказу {index + 1}.",
        )
        orders.append(order)
    session.add_all(orders)
    session.flush()
    return orders


def assert_seed_counts(session: Session, models: ModuleType) -> dict[str, int]:
    expected = {
        "roles": 4,
        "employees": 9,
        "clients": 75,
        "tour_operators": 10,
        "countries": 10,
        "destinations": 25,
        "departure_cities": 20,
        "tours": 50,
        "client_requests": 60,
        "orders": 40,
        "employee_refresh_sessions": 0,
    }
    model_by_table = {
        model.__tablename__: model
        for model in (
            models.Role,
            models.Employee,
            models.Client,
            models.TourOperator,
            models.Country,
            models.Destination,
            models.DepartureCity,
            models.Tour,
            models.ClientRequest,
            models.Order,
            models.EmployeeRefreshSession,
        )
    }
    actual = {
        table: session.query(model).count()
        for table, model in model_by_table.items()
    }
    differences = [
        f"{table}: expected {expected[table]}, found {actual[table]}"
        for table in expected
        if actual[table] != expected[table]
    ]
    if differences:
        raise RuntimeError("Seed verification failed: " + "; ".join(differences))
    return actual


def verify_seed_invariants(session: Session, models: ModuleType) -> None:
    active_role_counts = {
        slug: session.query(models.Employee)
        .join(models.Role)
        .filter(models.Role.slug == slug, models.Employee.is_blocked.is_(False))
        .count()
        for slug in ("director", "admin", "product_manager", "client_manager")
    }
    if active_role_counts != {
        "director": 1,
        "admin": 1,
        "product_manager": 2,
        "client_manager": 3,
    }:
        raise RuntimeError(f"Unexpected active employee role counts: {active_role_counts}")

    blocked_count = (
        session.query(models.Employee)
        .filter(models.Employee.is_blocked.is_(True))
        .count()
    )
    if blocked_count != 2:
        raise RuntimeError(f"Expected 2 blocked employees, found {blocked_count}.")

    coverage = (
        (
            "tour operators",
            models.Tour.operator_id,
            models.TourOperator,
        ),
        (
            "destinations",
            models.Tour.destination_id,
            models.Destination,
        ),
        (
            "departure cities",
            models.Tour.departure_city_id,
            models.DepartureCity,
        ),
    )
    for label, foreign_key, referenced_model in coverage:
        referenced_count = session.query(referenced_model).count()
        used_count = session.query(foreign_key).distinct().count()
        if used_count != referenced_count:
            raise RuntimeError(
                f"Expected all {referenced_count} {label} to be used by tours, "
                f"found {used_count}."
            )

    countries_without_destinations = (
        session.query(models.Country)
        .outerjoin(models.Destination, models.Destination.country_id == models.Country.id)
        .filter(models.Destination.id.is_(None))
        .count()
    )
    if countries_without_destinations:
        raise RuntimeError("Every country must have at least one destination.")

    requests_with_wrong_employee_role = (
        session.query(models.ClientRequest)
        .join(models.Employee)
        .join(models.Role)
        .filter(models.Role.slug != "client_manager")
        .count()
    )
    if requests_with_wrong_employee_role:
        raise RuntimeError("Every client request must belong to a client manager.")

    for order in session.query(models.Order).all():
        request = order.request
        tour_destination = session.get(models.Destination, order.tour.destination_id)
        if request.client_id != order.client_id:
            raise RuntimeError(f"Order {order.id} does not match its request's client.")
        if order.employee.role.slug != "client_manager":
            raise RuntimeError(f"Order {order.id} is not assigned to a client manager.")
        matching_direction = any(
            (
                item["kind"] == "destination"
                and item["id"] == tour_destination.id
            )
            or (
                item["kind"] == "country"
                and item["id"] == tour_destination.country_id
            )
            for item in request.desired_direction
        )
        if not matching_direction:
            raise RuntimeError(
                f"Order {order.id}'s tour destination does not match its request."
            )


def main() -> None:
    args = parse_args()
    if args.database_url:
        os.environ["DATABASE_URL"] = args.database_url

    # The project's default SQLite URL is relative to backend/.
    os.chdir(BACKEND_DIR)
    sys.path.insert(0, str(BACKEND_DIR))

    from alembic import command
    from alembic.config import Config

    from app import models
    from app.database import SessionLocal
    from app.security import hash_password

    command.upgrade(Config(str(BACKEND_DIR / "alembic.ini")), "head")

    with SessionLocal.begin() as session:
        if args.reset:
            clear_data(session, models)
        else:
            ensure_database_is_empty(session, models)

        _, client_managers = create_employees(session, models, hash_password)
        clients = create_clients(session, models)
        countries, destinations, departure_cities, operators = create_reference_data(
            session, models
        )
        tours = create_tours(session, models, destinations, departure_cities, operators)
        requests = create_requests(
            session,
            models,
            clients,
            client_managers,
            countries,
            destinations,
            departure_cities,
            tours,
        )
        create_orders(session, models, requests, client_managers, tours)
        verify_seed_invariants(session, models)
        counts = assert_seed_counts(session, models)

    print("Тестовые данные созданы:")
    for table, count in counts.items():
        print(f"  {table}: {count}")
    print(f"Пароль сотрудников: {PASSWORD}")


if __name__ == "__main__":
    main()
