from mongoengine import Document, StringField, DateTimeField, UUIDField # type: ignore
import uuid

class Employee(Document):
    """
    Mirrors the Employee collection created by your colleague's hiring pipeline.
    This model is READ-ONLY from the onboarding side.
    """
    meta = {"collection": "employees", "db_alias": "hr_db"}

    id = UUIDField(primary_key=True, default=uuid.uuid4)
    full_name = StringField(required=True)
    email = StringField(required=True)
    phone = StringField()
    job_title = StringField(required=True)
    department = StringField(required=True)
    start_date = DateTimeField(required=True)
    status = StringField(
        choices=["screened", "interviewed", "hired", "onboarding", "active"],
        default="hired"
    )
    hired_at = DateTimeField()
    offer_accepted_at = DateTimeField()