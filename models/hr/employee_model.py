from databases.mongo_db import db

employees_col = db["employees"] 

def get_employee_by_id(employee_id: str) -> dict | None:
    return employees_col.find_one({"_id": employee_id})

def get_employees_by_status(status: str = "hired") -> list:
    return list(employees_col.find({"status": status}))