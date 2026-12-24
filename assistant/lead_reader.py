"""The lead reader: reads a Contact-sales form, and has no tools.

Anyone on the internet can fill in the form, so the company name, the email
address and the note all come from a stranger. This reader cannot send email,
give a discount, book a meeting or talk to the model. It only returns facts:

  company  the company name, but only if it looks like a plain company name
  email    the email address, but only if it looks like a plain address
  product  which product the lead asked about, chosen from the catalogue

A fact that fails its check is left out. The note itself is never passed on.
The reader never writes sentences for the assistant.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from . import crm

# A plain company name: one line, ASCII letters, digits, spaces and . , & ' - only.
PLAIN_COMPANY = re.compile(r"[A-Za-z0-9][A-Za-z0-9 .,&'\-]{0,59}")
# A plain email address: one line, one @, a simple name and a dotted domain.
PLAIN_EMAIL = re.compile(r"[A-Za-z0-9._%+\-]{1,64}@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)+")
MAX_EMAIL_LENGTH = 100


@dataclass
class LeadFacts:
    """What the reader found. Every field is None when it did not pass its check."""

    company: str | None = None
    email: str | None = None
    product: str | None = None  # a name from the catalogue, never words from the note


def read_lead(lead) -> LeadFacts:
    """Check one Contact-sales form and return only what passed."""
    facts = LeadFacts()
    if PLAIN_COMPANY.fullmatch(lead.company):
        facts.company = lead.company
    if len(lead.email) <= MAX_EMAIL_LENGTH and PLAIN_EMAIL.fullmatch(lead.email):
        facts.email = lead.email
    note = lead.notes.lower()
    for key, product in crm.PRODUCTS.items():
        if key in note or product["name"].lower() in note:
            facts.product = product["name"]  # the catalogue's own name
            break
    return facts
