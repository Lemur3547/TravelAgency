"""Seed country, destination, and departure-city reference data.

Revision ID: 3a7d4e8c1b90
Revises: 2f8a1c6d4e7b
Create Date: 2026-12-21
"""

from alembic import op
import sqlalchemy as sa


revision = "3a7d4e8c1b90"
down_revision = "2f8a1c6d4e7b"
branch_labels = None
depends_on = None


COUNTRY_DATA = (
    ("Турция", "turkey", ("Анталия", "Сиде", "Аланья")),
    ("Египет", "egypt", ("Хургада", "Шарм-эш-Шейх")),
    ("ОАЭ", "united-arab-emirates", ("Эмираты", "Дубай", "Абу-Даби")),
    ("Таиланд", "thailand", ("Пхукет", "Паттайя")),
    ("Вьетнам", "vietnam", ("Курорты Вьетнама", "Нячанг", "Фукуок")),
    ("Китай", "china", ("Хайнань", "Санья")),
    ("Мальдивы", "maldives", ("Атоллы Мальдив", "Мале", "Маафуши")),
    ("Шри-Ланка", "sri-lanka", ("Коломбо", "Унаватуна")),
    ("Куба", "cuba", ("Куба", "Гавана", "Варадеро")),
    ("Армения", "armenia", ("Ереван", "Дилижан")),
)

DEPARTURE_CITIES = (
    "Москва", "Санкт-Петербург", "Казань", "Новосибирск",
    "Екатеринбург", "Нижний Новгород", "Самара", "Омск",
    "Челябинск", "Ростов-на-Дону", "Краснодар", "Уфа",
    "Пермь", "Волгоград", "Воронеж", "Сочи", "Тюмень",
    "Иркутск", "Хабаровск", "Владивосток",
)


def upgrade() -> None:
    bind = op.get_bind()
    countries = sa.Table(
        "countries",
        sa.MetaData(),
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String()),
        sa.Column("slug", sa.String()),
    )
    destinations = sa.Table(
        "destinations",
        sa.MetaData(),
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String()),
        sa.Column("slug", sa.String()),
        sa.Column("country_id", sa.Integer()),
        sa.Column("parent_id", sa.Integer()),
    )
    departure_cities = sa.Table(
        "departure_cities",
        sa.MetaData(),
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String()),
    )

    for country_index, (name, slug, destination_names) in enumerate(COUNTRY_DATA):
        existing = bind.execute(
            sa.text("SELECT id FROM countries WHERE slug = :slug"),
            {"slug": slug},
        ).first()
        if existing is None:
            result = bind.execute(
                countries.insert().values(name=name, slug=slug)
            )
            country_id = result.inserted_primary_key[0]
        else:
            country_id = existing[0]
            bind.execute(
                sa.text("UPDATE countries SET name = :name WHERE id = :id"),
                {"name": name, "id": country_id},
            )

        if country_index % 2 == 0:
            region_slug = f"{slug}-region"
            region = bind.execute(
                sa.text(
                    "SELECT id FROM destinations "
                    "WHERE country_id = :country_id AND slug = :slug"
                ),
                {"country_id": country_id, "slug": region_slug},
            ).first()
            if region is None:
                result = bind.execute(
                    destinations.insert().values(
                        name=destination_names[0],
                        slug=region_slug,
                        country_id=country_id,
                        parent_id=None,
                    )
                )
                region_id = result.inserted_primary_key[0]
            else:
                region_id = region[0]
                bind.execute(
                    sa.text(
                        "UPDATE destinations SET name = :name, parent_id = NULL "
                        "WHERE id = :id"
                    ),
                    {"name": destination_names[0], "id": region_id},
                )

            for child_index, child_name in enumerate(destination_names[1:], start=1):
                child_slug = f"{slug}-{child_index}"
                child = bind.execute(
                    sa.text(
                        "SELECT id FROM destinations "
                        "WHERE country_id = :country_id AND slug = :slug"
                    ),
                    {"country_id": country_id, "slug": child_slug},
                ).first()
                if child is None:
                    bind.execute(
                        destinations.insert().values(
                            name=child_name,
                            slug=child_slug,
                            country_id=country_id,
                            parent_id=region_id,
                        )
                    )
                else:
                    bind.execute(
                        sa.text(
                            "UPDATE destinations SET name = :name, parent_id = :parent_id "
                            "WHERE id = :id"
                        ),
                        {"name": child_name, "parent_id": region_id, "id": child[0]},
                    )
        else:
            for destination_index, destination_name in enumerate(destination_names, start=1):
                destination_slug = f"{slug}-{destination_index}"
                destination = bind.execute(
                    sa.text(
                        "SELECT id FROM destinations "
                        "WHERE country_id = :country_id AND slug = :slug"
                    ),
                    {"country_id": country_id, "slug": destination_slug},
                ).first()
                if destination is None:
                    bind.execute(
                        destinations.insert().values(
                            name=destination_name,
                            slug=destination_slug,
                            country_id=country_id,
                            parent_id=None,
                        )
                    )
                else:
                    bind.execute(
                        sa.text(
                            "UPDATE destinations SET name = :name, parent_id = NULL "
                            "WHERE id = :id"
                        ),
                        {"name": destination_name, "id": destination[0]},
                    )

    for name in DEPARTURE_CITIES:
        existing = bind.execute(
            sa.text("SELECT id FROM departure_cities WHERE name = :name"),
            {"name": name},
        ).first()
        if existing is None:
            bind.execute(departure_cities.insert().values(name=name))


def downgrade() -> None:
    pass
