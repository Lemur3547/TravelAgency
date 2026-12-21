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
    "Москва",
    "Санкт-Петербург",
    "Казань",
    "Новосибирск",
    "Екатеринбург",
    "Нижний Новгород",
    "Самара",
    "Омск",
    "Челябинск",
    "Ростов-на-Дону",
    "Краснодар",
    "Уфа",
    "Пермь",
    "Волгоград",
    "Воронеж",
    "Сочи",
    "Тюмень",
    "Иркутск",
    "Хабаровск",
    "Владивосток",
)


def ensure_reference_data(session, models):
    countries = []
    destinations = []

    for country_index, (name, slug, destination_names) in enumerate(COUNTRY_DATA):
        country = (
            session.query(models.Country)
            .filter(models.Country.slug == slug)
            .first()
        )
        if country is None:
            country = models.Country(name=name, slug=slug)
            session.add(country)
            session.flush()
        else:
            country.name = name
        countries.append(country)

        country_destinations = []
        is_three_level = country_index % 2 == 0
        if is_three_level:
            region_slug = f"{slug}-region"
            region = (
                session.query(models.Destination)
                .filter(
                    models.Destination.country_id == country.id,
                    models.Destination.slug == region_slug,
                )
                .first()
            )
            if region is None:
                region = models.Destination(
                    name=destination_names[0],
                    slug=region_slug,
                    country_id=country.id,
                )
                session.add(region)
                session.flush()
            else:
                region.name = destination_names[0]
            country_destinations.append(region)

            for child_index, child_name in enumerate(destination_names[1:], start=1):
                child_slug = f"{slug}-{child_index}"
                child = (
                    session.query(models.Destination)
                    .filter(
                        models.Destination.country_id == country.id,
                        models.Destination.slug == child_slug,
                    )
                    .first()
                )
                if child is None:
                    child = models.Destination(
                        name=child_name,
                        slug=child_slug,
                        country_id=country.id,
                        parent_id=region.id,
                    )
                    session.add(child)
                    session.flush()
                else:
                    child.name = child_name
                    child.parent_id = region.id
                country_destinations.append(child)
        else:
            for destination_index, destination_name in enumerate(destination_names, start=1):
                destination_slug = f"{slug}-{destination_index}"
                destination = (
                    session.query(models.Destination)
                    .filter(
                        models.Destination.country_id == country.id,
                        models.Destination.slug == destination_slug,
                    )
                    .first()
                )
                if destination is None:
                    destination = models.Destination(
                        name=destination_name,
                        slug=destination_slug,
                        country_id=country.id,
                    )
                    session.add(destination)
                    session.flush()
                else:
                    destination.name = destination_name
                    destination.parent_id = None
                country_destinations.append(destination)

        destinations.extend(country_destinations)

    departure_cities = []
    for name in DEPARTURE_CITIES:
        departure_city = (
            session.query(models.DepartureCity)
            .filter(models.DepartureCity.name == name)
            .first()
        )
        if departure_city is None:
            departure_city = models.DepartureCity(name=name)
            session.add(departure_city)
            session.flush()
        departure_cities.append(departure_city)

    session.flush()
    return countries, destinations, departure_cities
