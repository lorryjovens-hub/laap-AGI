"""Minimal ontology for the Mathematical Universe Graph."""
from .models import EntityType

RELATIONS = {
    "is_a","instance_of","defines","has_property","related_to","generalizes",
    "specializes","implies","contradicts","proves","disproves","has_counterexample",
    "formalized_by","derived_from","applies_to","analogous_to","uses","tested_by","cites",
}

PARENT_TYPES = {
    EntityType.STRUCTURE:(EntityType.OBJECT,),
    EntityType.DEFINITION:(EntityType.OBJECT,EntityType.STRUCTURE),
    EntityType.PROPERTY:(EntityType.OBJECT,EntityType.STRUCTURE),
    EntityType.THEOREM:(EntityType.PROBLEM,EntityType.STRUCTURE,EntityType.PROPERTY),
    EntityType.PROOF:(EntityType.THEOREM,EntityType.CONJECTURE),
    EntityType.COUNTEREXAMPLE:(EntityType.CONJECTURE,EntityType.THEOREM),
    EntityType.EXPERIMENT:(EntityType.PROBLEM,EntityType.CONJECTURE),
}

def validate_relation(relation: str) -> None:
    if relation not in RELATIONS:
        raise ValueError(f"Unknown mathematical relation: {relation}")
