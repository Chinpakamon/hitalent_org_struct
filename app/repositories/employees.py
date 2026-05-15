from datetime import date

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.employee import Employee


class EmployeeRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(
        self, department_id: int, full_name: str, position: str, hired_at: date | None
    ) -> Employee:
        employee = Employee(
            department_id=department_id,
            full_name=full_name,
            position=position,
            hired_at=hired_at,
        )
        self.db.add(employee)
        self.db.flush()
        self.db.refresh(employee)
        return employee

    def list_by_department(self, department_id: int) -> list[Employee]:
        statement = (
            select(Employee)
            .where(Employee.department_id == department_id)
            .order_by(Employee.full_name, Employee.created_at)
        )
        return list(self.db.scalars(statement).all())

    def reassign_department(self, from_department_id: int, to_department_id: int) -> None:
        self.db.execute(
            update(Employee)
            .where(Employee.department_id == from_department_id)
            .values(department_id=to_department_id)
        )
        self.db.flush()