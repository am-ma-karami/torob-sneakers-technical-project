from typing import Literal
from uuid import UUID

from pydantic import Field, field_validator, model_validator

from app.schemas.search import StrictModel


class AdvisorTurn(StrictModel):
    request_id: UUID
    defer_explanation: bool = False
    version: int = Field(ge=0, le=100000)
    action: Literal["message", "choice", "confirm", "reset"] = "message"
    message: str = Field(default="", max_length=400)
    choice: str = Field(default="", max_length=80)

    @field_validator("message")
    @classmethod
    def clean(cls, value):
        return value.strip()

    @model_validator(mode="after")
    def payload(self):
        if self.action == "message" and (not self.message or self.choice):
            raise ValueError("Message action requires only nonblank message")
        if self.action == "choice" and (not self.choice or self.message):
            raise ValueError("Choice action requires only choice")
        if self.action in {"confirm", "reset"} and (self.message or self.choice):
            raise ValueError("Action does not accept text or choice")
        return self
