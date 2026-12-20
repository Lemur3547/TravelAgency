from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import crud, schemas
from ..auth_dependencies import get_current_employee, require_roles
from ..database import get_db

router = APIRouter(
    prefix="/api/tours",
    tags=["Tours"],
    dependencies=[
        Depends(require_roles("client_manager", "product_manager", "director"))
    ],
)


@router.get("/", response_model=list[schemas.TourResponse])
def read_tours(
    search: str | None = Query(None, max_length=100),
    destination_id: int | None = Query(None, gt=0),
    departure_city_id: int | None = Query(None, gt=0),
    min_price: Decimal | None = Query(None, ge=0),
    max_price: Decimal | None = Query(None, ge=0),
    is_available: bool | None = None,
    sort_by: Literal["date", "price", "title"] = "date",
    sort_order: Literal["asc", "desc"] = "asc",
    db: Session = Depends(get_db),
):
    normalized_search = search.strip() if search and search.strip() else None
    if min_price is not None and max_price is not None and min_price > max_price:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Минимальная цена не может быть больше максимальной",
        )
    return crud.get_tours(
        db,
        search=normalized_search,
        destination_id=destination_id,
        departure_city_id=departure_city_id,
        min_price=min_price,
        max_price=max_price,
        is_available=is_available,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.get("/{tour_id}", response_model=schemas.TourResponse)
def read_tour(tour_id: int, db: Session = Depends(get_db)):
    db_tour = crud.get_tour(db, tour_id)
    if db_tour is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Тур не найден")
    return db_tour


@router.post(
    "/",
    response_model=schemas.TourResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles("product_manager", "director"))],
)
def create_tour(tour: schemas.TourCreate, db: Session = Depends(get_db)):
    try:
        return crud.create_tour(db, tour)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Указанный туроператор, направление или город вылета не найден",
        ) from exc


@router.put(
    "/{tour_id}",
    response_model=schemas.TourResponse,
    dependencies=[Depends(require_roles("product_manager", "director"))],
)
def update_tour(
    tour_id: int,
    tour_update: schemas.TourUpdate,
    db: Session = Depends(get_db),
):
    db_tour = crud.get_tour(db, tour_id)
    if db_tour is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Тур не найден")

    update_data = tour_update.model_dump(exclude_unset=True)
    if any(value is None for value in update_data.values()):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Поля тура нельзя сбросить в null",
        )

    try:
        return crud.update_tour(db, db_tour, tour_update)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Указанный туроператор, направление или город вылета не найден",
        ) from exc


@router.delete(
    "/{tour_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_roles("product_manager", "director"))],
)
def delete_tour(tour_id: int, db: Session = Depends(get_db)):
    db_tour = crud.get_tour(db, tour_id)
    if db_tour is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Тур не найден")
    try:
        crud.delete_tour(db, db_tour)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Нельзя удалить тур, по которому оформлен заказ",
        ) from exc
