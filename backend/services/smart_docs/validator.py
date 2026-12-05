from datetime import date
from pydantic import BaseModel, Field, ValidationError, field_validator


class HolidayRecord(BaseModel):
    holiday_date: date
    description: str = Field(min_length=3)

    @field_validator("description")
    @classmethod
    def clean_description(cls, value: str) -> str:
        return " ".join(value.split())


def validate_holiday_records(records: list[dict]) -> dict:
    valid_records = []
    invalid_records = []

    for index, record in enumerate(records):
        try:
            validated = HolidayRecord.model_validate(record)
            valid_records.append(validated.model_dump(mode="json"))

        except ValidationError as exc:
            invalid_records.append({
                "record_index": index,
                "errors": exc.errors(include_url=False),
            })

    return {
        "valid_records": valid_records,
        "invalid_records": invalid_records,
        "valid_count": len(valid_records),
        "invalid_count": len(invalid_records),
        "ready_for_review": (
            len(valid_records) > 0
            and len(invalid_records) == 0
        ),
    }