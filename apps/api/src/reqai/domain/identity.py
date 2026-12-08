from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class VerifiedIdentity:
    subject: str
    email_normalized: str

