from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.department import DepartmentCreate, DepartmentRead, DepartmentTree, DepartmentUpdate
from app.schemas.employee import EmployeeCreate, EmployeeRead
from app.services.departments import DepartmentService
from app.services.employees import EmployeeService

router = APIRouter(prefix="/departments", tags=["departments"])


@router.post("/", response_model=DepartmentRead, status_code=status.HTTP_201_CREATED)
def create_department(payload: DepartmentCreate, db: Session = Depends(get_db)):
    return DepartmentService(db).create_department(payload)


@router.post("/{department_id}/employees/", response_model=EmployeeRead, status_code=status.HTTP_201_CREATED)
def create_employee(
    department_id: int,
    payload: EmployeeCreate,
    db: Session = Depends(get_db),
):
    return EmployeeService(db).create_employee(department_id, payload)


@router.get("/{department_id}", response_model=DepartmentTree)
def get_department(
    department_id: int,
    depth: Annotated[int, Query(ge=0, le=5)] = 1,
    include_employees: bool = True,
    db: Session = Depends(get_db),
):
    return DepartmentService(db).get_department_tree(department_id, depth, include_employees)


@router.patch("/{department_id}", response_model=DepartmentRead)
def update_department(
    department_id: int,
    payload: DepartmentUpdate,
    db: Session = Depends(get_db),
):
    return DepartmentService(db).update_department(department_id, payload)


@router.delete("/{department_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_department(
    department_id: int,
    response: Response,
    mode: Literal["cascade", "reassign"] = "cascade",
    reassign_to_department_id: int | None = None,
    db: Session = Depends(get_db),
):
    DepartmentService(db).delete_department(department_id, mode, reassign_to_department_id)
    response.status_code = status.HTTP_204_NO_CONTENT
    return None
