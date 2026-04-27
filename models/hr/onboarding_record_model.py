from mongoengine import Document, StringField, DateTimeField, ListField, UUIDField, ReferenceField # type: ignore
import uuid
from .employee_model import Employee

class OnboardingRecord(Document):
    meta = {"collection": "onboarding_records", "db_alias": "hr_db"}

    id = UUIDField(primary_key=True, default=uuid.uuid4)
    employee = ReferenceField(Employee, required=True)      # ref to colleague's doc
    onboarding_status = StringField(
        choices=["pending", "in_progress", "completed"],
        default="pending"
    )
    assigned_buddy = StringField()                          # buddy employee name/id
    equipment_list = ListField(StringField())               # ["laptop", "monitor", ...]
    access_list = ListField(StringField())                  # ["slack", "jira", "github"]
    welcome_sent_at = DateTimeField()
    created_at = DateTimeField()
    completed_at = DateTimeField()