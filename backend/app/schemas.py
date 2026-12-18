import re
from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from typing import Optional

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)


def _validate_legal_entity_inn(value: str) -> str:
    if len(value) != 10 or not value.isascii() or not value.isdigit():
        raise ValueError("ИНН юридического лица должен состоять из 10 цифр")

    weights = (2, 4, 10, 3, 5, 9, 4, 6, 8)
    checksum = sum(int(digit) * weight for digit, weight in zip(value[:9], weights))
    if checksum % 11 % 10 != int(value[9]):
        raise ValueError("Указан некорректный ИНН")

    return value


def _normalize_russian_phone(value: object) -> object:
    if not isinstance(value, str) or not re.fullmatch(r"\+?[\d\s()-]+", value):
        raise ValueError("Введите корректный номер телефона")
    if "+" in value and not value.lstrip().startswith("+"):
        raise ValueError("Введите корректный номер телефона")

    digits = re.sub(r"\D", "", value)
    if value.lstrip().startswith("+") and not digits.startswith("7"):
        raise ValueError("Для международного формата используйте код +7")
    if len(digits) == 10:
        national_number = digits
    elif len(digits) == 11 and digits[0] in {"7", "8"}:
        national_number = digits[1:]
    else:
        raise ValueError("Номер должен содержать код страны и 10 цифр")

    if national_number[0] not in "3456789":
        raise ValueError("Введите корректный номер телефона")

    return f"+7{national_number}"


def _validate_name(value: Optional[str], alphabet: str) -> Optional[str]:
    if value is None:
        return None
    if alphabet == "russian":
        pattern = r"^[А-Яа-яЁё]+(?:[- ][А-Яа-яЁё]+)*$"
    else:
        pattern = r"^[A-Za-z]+(?:[- ][A-Za-z]+)*$"
    if not re.fullmatch(pattern, value):
        language = "русские" if alphabet == "russian" else "латинские"
        raise ValueError(f"Используйте только {language} буквы")
    return value


def _normalize_passport_number(value: object, expected_length: int) -> Optional[str]:
    if value is None:
        return None
    if not isinstance(value, str) or not re.fullmatch(r"[0-9 ]+", value):
        raise ValueError("Номер паспорта должен состоять из цифр")
    series_length = 4 if expected_length == 10 else 2
    formatted_pattern = rf"[0-9]{{{series_length}}} [0-9]{{{expected_length - series_length}}}"
    if " " in value and not re.fullmatch(formatted_pattern, value):
        raise ValueError("Номер паспорта указан в неверном формате")
    digits = value.replace(" ", "")
    if len(digits) != expected_length:
        raise ValueError(f"Номер паспорта должен содержать {expected_length} цифр")
    return digits


class ClientBase(BaseModel):
    last_name: str = Field(..., min_length=1, max_length=50)
    first_name: str = Field(..., min_length=1, max_length=50)
    father_name: Optional[str] = Field(None, max_length=50)
    passport_number: Optional[str] = Field(None, max_length=11)
    birth_date: Optional[date] = None
    foreign_passport_number: Optional[str] = Field(None, max_length=10)
    latin_first_name: Optional[str] = Field(None, min_length=1, max_length=50)
    latin_last_name: Optional[str] = Field(None, min_length=1, max_length=50)
    foreign_passport_expire_date: Optional[date] = None
    phone: str = Field(..., min_length=1, max_length=15)
    email: EmailStr = Field(..., max_length=255)

    @field_validator("last_name", "first_name")
    @classmethod
    def validate_russian_name(cls, value: str) -> str:
        return _validate_name(value, "russian") or value

    @field_validator("father_name")
    @classmethod
    def validate_russian_father_name(cls, value: Optional[str]) -> Optional[str]:
        return _validate_name(value, "russian")

    @field_validator("latin_first_name", "latin_last_name")
    @classmethod
    def validate_latin_name(cls, value: Optional[str]) -> Optional[str]:
        return _validate_name(value, "latin")

    @field_validator("passport_number", mode="before")
    @classmethod
    def normalize_passport_number(cls, value: object) -> Optional[str]:
        return _normalize_passport_number(value, 10)

    @field_validator("foreign_passport_number", mode="before")
    @classmethod
    def normalize_foreign_passport_number(cls, value: object) -> Optional[str]:
        return _normalize_passport_number(value, 9)

    @field_validator("phone", mode="before")
    @classmethod
    def normalize_phone(cls, value: object) -> object:
        return _normalize_russian_phone(value)


class ClientCreate(ClientBase):
    pass


class ClientUpdate(BaseModel):
    last_name: Optional[str] = Field(None, min_length=1, max_length=50)
    first_name: Optional[str] = Field(None, min_length=1, max_length=50)
    father_name: Optional[str] = Field(None, max_length=50)
    passport_number: Optional[str] = Field(None, max_length=11)
    birth_date: Optional[date] = None
    foreign_passport_number: Optional[str] = Field(None, max_length=10)
    latin_first_name: Optional[str] = Field(None, min_length=1, max_length=50)
    latin_last_name: Optional[str] = Field(None, min_length=1, max_length=50)
    foreign_passport_expire_date: Optional[date] = None
    phone: Optional[str] = Field(None, min_length=1, max_length=15)
    email: Optional[EmailStr] = Field(None, max_length=255)

    @field_validator("last_name", "first_name")
    @classmethod
    def validate_russian_name(cls, value: Optional[str]) -> Optional[str]:
        return _validate_name(value, "russian")

    @field_validator("father_name")
    @classmethod
    def validate_russian_father_name(cls, value: Optional[str]) -> Optional[str]:
        return _validate_name(value, "russian")

    @field_validator("latin_first_name", "latin_last_name")
    @classmethod
    def validate_latin_name(cls, value: Optional[str]) -> Optional[str]:
        return _validate_name(value, "latin")

    @field_validator("passport_number", mode="before")
    @classmethod
    def normalize_passport_number(cls, value: object) -> Optional[str]:
        return _normalize_passport_number(value, 10)

    @field_validator("foreign_passport_number", mode="before")
    @classmethod
    def normalize_foreign_passport_number(cls, value: object) -> Optional[str]:
        return _normalize_passport_number(value, 9)

    @field_validator("phone", mode="before")
    @classmethod
    def normalize_phone(cls, value: object) -> object:
        if value is None:
            return None
        return _normalize_russian_phone(value)


class ClientResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    last_name: str
    first_name: str
    father_name: Optional[str]
    passport_number: Optional[str]
    birth_date: Optional[date]
    foreign_passport_number: Optional[str]
    latin_first_name: Optional[str]
    latin_last_name: Optional[str]
    foreign_passport_expire_date: Optional[date]
    phone: str
    email: EmailStr
    created_at: datetime
    updated_at: datetime


class ClientPageResponse(BaseModel):
    items: list[ClientResponse]
    total: int


RequestStatus = Literal["Новая", "В работе", "Оформлена", "Отменена"]


class DesiredDirectionItem(BaseModel):
    kind: Literal["country", "destination"]
    id: int = Field(..., gt=0)


class ClientRequestFields(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    client_id: int = Field(..., gt=0)
    departure_city_id: int = Field(..., gt=0)
    desired_direction: list[DesiredDirectionItem] = Field(..., min_length=1)
    desired_start_date: Optional[date] = None
    desired_end_date: Optional[date] = None
    min_nights: Optional[int] = Field(None, ge=1, le=30)
    max_nights: Optional[int] = Field(None, ge=1, le=30)
    tourists: int = Field(..., ge=1, le=9)
    min_budget: Optional[Decimal] = Field(None, ge=0, max_digits=12, decimal_places=2)
    max_budget: Optional[Decimal] = Field(None, ge=0, max_digits=12, decimal_places=2)
    wishes: Optional[str] = Field(None, max_length=5000)

    @model_validator(mode="after")
    def validate_ranges(self):
        direction_keys = {
            (item.kind, item.id) for item in self.desired_direction
        }
        if len(direction_keys) != len(self.desired_direction):
            raise ValueError("Направления не должны повторяться")

        if (self.desired_start_date is None) != (self.desired_end_date is None):
            raise ValueError("Укажите обе даты желаемого периода")
        if (
            self.desired_start_date is not None
            and self.desired_end_date is not None
            and self.desired_start_date > self.desired_end_date
        ):
            raise ValueError("Дата начала не может быть позже даты окончания")

        if (self.min_nights is None) != (self.max_nights is None):
            raise ValueError("Укажите минимальную и максимальную продолжительность")
        if (
            self.min_nights is not None
            and self.max_nights is not None
            and self.min_nights > self.max_nights
        ):
            raise ValueError("Минимальная продолжительность не может превышать максимальную")

        if (
            self.min_budget is not None
            and self.max_budget is not None
            and self.min_budget > self.max_budget
        ):
            raise ValueError("Минимальный бюджет не может превышать максимальный")
        return self


class ClientRequestCreate(ClientRequestFields):
    pass


class ClientRequestUpdate(ClientRequestFields):
    status: RequestStatus


class ClientRequestResponse(ClientRequestFields):
    model_config = ConfigDict(from_attributes=True)

    id: int
    employee_id: int
    client_name: str
    client_phone: str
    employee_name: str
    departure_city: str
    desired_direction_names: list[str]
    status: RequestStatus
    created_at: datetime
    updated_at: datetime


class OrderCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    request_id: int = Field(..., gt=0)
    client_id: int = Field(..., gt=0)
    tour_id: int = Field(..., gt=0)
    note: Optional[str] = Field(None, max_length=5000)


OrderStatus = Literal["Новый", "В работе", "Подтверждён", "Завершён", "Отменён"]
OrderPaymentStatus = Literal[
    "Не оплачено", "Частично оплачено", "Оплачено", "Возврат"
]


class OrderUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    request_id: Optional[int] = Field(None, gt=0)
    client_id: Optional[int] = Field(None, gt=0)
    tour_id: Optional[int] = Field(None, gt=0)
    status: Optional[OrderStatus] = None
    payment_status: Optional[OrderPaymentStatus] = None
    note: Optional[str] = Field(None, max_length=5000)

    @model_validator(mode="after")
    def require_update_fields(self):
        if not self.model_fields_set:
            raise ValueError("Укажите хотя бы одно поле для изменения")
        return self


class OrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    request_id: int
    client_id: int
    client_name: str
    employee_id: int
    employee_name: str
    tour_id: int
    tour_title: str
    client_price: Decimal
    commission_percent: Decimal
    agency_price: Decimal
    agency_commission: Decimal
    status: str
    payment_status: str
    note: Optional[str]
    created_at: datetime
    updated_at: datetime


class TourOperatorBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=50)
    legal_name: str = Field(..., min_length=1, max_length=255)
    inn: str = Field(..., min_length=1, max_length=10)
    address: str = Field(..., min_length=1, max_length=255)
    phone: str = Field(..., min_length=12, max_length=12, pattern=r"^\+7[3-9]\d{9}$")
    email: EmailStr = Field(..., max_length=255)
    website: str = Field(..., min_length=1, max_length=255)
    is_active: bool = True

    @field_validator("inn")
    @classmethod
    def validate_inn(cls, value: str) -> str:
        return _validate_legal_entity_inn(value)

    @field_validator("phone", mode="before")
    @classmethod
    def normalize_phone(cls, value: object) -> object:
        return _normalize_russian_phone(value)


class TourOperatorCreate(TourOperatorBase):
    pass


class TourOperatorUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=50)
    legal_name: Optional[str] = Field(None, min_length=1, max_length=255)
    inn: Optional[str] = Field(None, min_length=1, max_length=10)
    address: Optional[str] = Field(None, min_length=1, max_length=255)
    phone: Optional[str] = Field(
        None,
        min_length=12,
        max_length=12,
        pattern=r"^\+7[3-9]\d{9}$",
    )
    email: Optional[EmailStr] = Field(None, max_length=255)
    website: Optional[str] = Field(None, min_length=1, max_length=255)
    is_active: Optional[bool] = None

    @field_validator("inn")
    @classmethod
    def validate_inn(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        return _validate_legal_entity_inn(value)

    @field_validator("phone", mode="before")
    @classmethod
    def normalize_phone(cls, value: object) -> object:
        if value is None:
            return None
        return _normalize_russian_phone(value)


class TourOperatorResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    legal_name: str
    inn: str
    address: str
    phone: str
    email: EmailStr
    website: str
    is_active: bool
    created_at: datetime


class CountryCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(..., min_length=1, max_length=100)
    slug: str = Field(..., min_length=1, max_length=100)


class CountryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str


class DestinationCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(..., min_length=1, max_length=100)
    slug: str = Field(..., min_length=1, max_length=100)
    country_id: int = Field(..., gt=0)
    parent_id: Optional[int] = Field(None, gt=0)


class DestinationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    country_id: int
    parent_id: Optional[int]


class DepartureCityCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(..., min_length=1, max_length=100)


class DepartureCityResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


MealType = Literal["Завтрак", "Полупансион", "Полный пансион", "Все включено", "Без питания"]


class TourBase(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    operator_id: int = Field(..., gt=0)
    title: str = Field(..., min_length=1, max_length=255)
    destination_id: int = Field(..., gt=0)
    departure_city_id: int = Field(..., gt=0)
    hotel_name: str = Field(..., min_length=1, max_length=255)
    room_type: str = Field(..., min_length=1, max_length=100)
    meal_type: MealType
    start_date: date
    nights: int = Field(..., ge=1, le=365)
    tourists: int = Field(..., ge=1, le=100)
    description: str = Field(default="", max_length=5000)
    is_available: bool = True
    client_price: Decimal = Field(..., gt=0, max_digits=12, decimal_places=2)
    commission_percent: Decimal = Field(
        ..., ge=0, le=100, max_digits=5, decimal_places=2
    )


class TourCreate(TourBase):
    pass


class TourUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    operator_id: Optional[int] = Field(None, gt=0)
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    destination_id: Optional[int] = Field(None, gt=0)
    departure_city_id: Optional[int] = Field(None, gt=0)
    hotel_name: Optional[str] = Field(None, min_length=1, max_length=255)
    room_type: Optional[str] = Field(None, min_length=1, max_length=100)
    meal_type: Optional[MealType] = None
    start_date: Optional[date] = None
    nights: Optional[int] = Field(None, ge=1, le=365)
    tourists: Optional[int] = Field(None, ge=1, le=100)
    description: Optional[str] = Field(None, max_length=5000)
    is_available: Optional[bool] = None
    client_price: Optional[Decimal] = Field(
        None, gt=0, max_digits=12, decimal_places=2
    )
    commission_percent: Optional[Decimal] = Field(
        None, ge=0, le=100, max_digits=5, decimal_places=2
    )


class TourResponse(TourBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    departure_city: str
    agency_price: Decimal
    agency_commission: Decimal


class RoleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str


class EmployeeDetails(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    last_name: str = Field(..., min_length=1, max_length=50)
    first_name: str = Field(..., min_length=1, max_length=50)
    father_name: Optional[str] = Field(None, max_length=50)
    passport_number: str = Field(..., max_length=11)
    login: str = Field(..., min_length=3, max_length=100)
    email: EmailStr = Field(..., max_length=255)
    phone: str = Field(..., min_length=1, max_length=15)

    @field_validator("last_name", "first_name")
    @classmethod
    def validate_russian_name(cls, value: str) -> str:
        return _validate_name(value, "russian") or value

    @field_validator("father_name")
    @classmethod
    def validate_russian_father_name(cls, value: Optional[str]) -> Optional[str]:
        return _validate_name(value, "russian")

    @field_validator("passport_number", mode="before")
    @classmethod
    def normalize_passport_number(cls, value: object) -> Optional[str]:
        return _normalize_passport_number(value, 10)

    @field_validator("phone", mode="before")
    @classmethod
    def normalize_phone(cls, value: object) -> object:
        return _normalize_russian_phone(value)

    @field_validator("login", mode="before")
    @classmethod
    def validate_login(cls, value: object) -> str:
        if not isinstance(value, str) or not re.fullmatch(
            r"[A-Za-z0-9._-]{3,100}", value
        ):
            raise ValueError("Логин должен содержать 3-100 латинских букв, цифр, ., _ или -")
        return value


class EmployeeRegistration(EmployeeDetails):
    role_id: int = Field(..., gt=0)


class DirectorSetupRequest(EmployeeDetails):
    password: str = Field(..., min_length=12, max_length=128)
    password_confirmation: str = Field(..., min_length=12, max_length=128)

    @model_validator(mode="after")
    def validate_password_confirmation(self):
        if self.password != self.password_confirmation:
            raise ValueError("Пароли не совпадают")
        return self


class EmployeeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    last_name: str
    first_name: str
    father_name: Optional[str]
    passport_number: str
    login: str
    email: EmailStr
    phone: str
    role: RoleResponse
    created_at: datetime
    updated_at: datetime
    is_activated: bool
    is_blocked: bool
    has_invitation: bool


class EmployeeInviteResponse(BaseModel):
    employee: EmployeeResponse
    activation_url: str


class LoginRequest(BaseModel):
    login: str = Field(..., min_length=1, max_length=100)
    password: str = Field(..., min_length=1, max_length=128)


class ActivateAccountRequest(BaseModel):
    invite_token: str = Field(..., min_length=20, max_length=200)
    password: str = Field(..., min_length=12, max_length=128)
    password_confirmation: str = Field(..., min_length=12, max_length=128)

    @model_validator(mode="after")
    def validate_password_confirmation(self):
        if self.password != self.password_confirmation:
            raise ValueError("Пароли не совпадают")
        return self


class ActivationLinkResponse(BaseModel):
    first_name: str
    last_name: str
