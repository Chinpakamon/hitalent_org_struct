from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.employee import Employee
from app.repositories.departments import DepartmentRepository
from app.repositories.employees import EmployeeRepository
from app.schemas.employee import EmployeeCreate


class EmployeeService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.departments = DepartmentRepository(db)
        self.employees = EmployeeRepository(db)

    def create_employee(self, department_id: int, payload: EmployeeCreate) -> Employee:
        if not self.departments.exists(department_id):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found")
        employee = self.employees.create(
            department_id=department_id,
            full_name=payload.full_name,
            position=payload.position,
            hired_at=payload.hired_at,
        )
        self.db.commit()
        return employee
