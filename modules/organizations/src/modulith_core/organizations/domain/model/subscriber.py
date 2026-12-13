from typing import NewType

from modulith_core.organizations.domain.model.person import PersonId

SubscriberId = NewType("SubscriberId", str)


def to_individual_subscriber_id(person_id: PersonId) -> SubscriberId:
    # The subscriptions module creates the individual subscriber on this same id: another derivation gives a person two subscribers
    return SubscriberId(person_id)
