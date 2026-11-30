"""Resolve DB-dependent gold BEFORE the candidate executes; never from its output."""

from sqlalchemy import select

from app.evaluations.grading import equivalent
from app.models.catalog import Measurement
from app.schemas.search import HardFilters

# Evaluation-owned ontology: do not infer completeness solely from whatever the
# production context builder happened to return. SQL is the numeric gold source.
NUMERIC_ATTRIBUTES = {
    "weight": [("weight_g", "g")],
    "drop": [("drop_mm", "mm")],
    "foam": [("midsole_firmness_asker_c", "Asker C"), ("midsole_softness_shore_a", "Shore A")],
    "width": [("interior_forefoot_width_mm", "mm")],
    "stack": [("heel_stack_mm", "mm"), ("forefoot_stack_mm", "mm")],
    "breathability": [("breathability_score_5", "1-5")],
    "durability": [("outsole_wear_mm", "mm")],
    "flexibility": [("bending_force_30deg_n", "N")],
    "cushioning": [("shock_absorption_heel_sa", "SA")],
}


def verify_requested_numeric_facts(context, rows, attributes, identifiers):
    if [p["product_id"] for p in context["products"]] != identifiers:
        raise ValueError("reference_identity_omitted")
    for sid in identifiers:
        for attr in attributes:
            if attr not in NUMERIC_ATTRIBUTES:
                continue
            found = False
            for field, unit in NUMERIC_ATTRIBUTES[attr]:
                row = rows.get((sid, field))
                if row is None or row.unit != unit:
                    continue
                fact = context["facts"].get(f"{sid}:{field}")
                if not fact or not equivalent(fact["value"], row.value) or fact["unit"] != unit:
                    raise ValueError("reference_requested_fact_omitted_or_changed")
                found = True
                if attr == "foam":
                    break
            if not found:
                fact = context["facts"].get(f"{sid}:missing:{attr}")
                if not fact or fact["value"] is not None:
                    raise ValueError("reference_unknown_fact_omitted")


def freeze(case, session):
    # Imports are local because targets consume frozen references at execution time.
    from app.evaluations.targets import MissingPrerequisite, rag_context, reference_eligible

    inp = case.input
    try:
        if case.task == "grounding":
            context = rag_context(
                session,
                inp["attributes"],
                kind=case.expected["response_type"],
                identifiers=case.expected["product_ids"],
                message=inp["q"],
            )
            # Verify the source builder's numeric facts independently of generated output.
            rows = {
                (m.shoe_id, m.key): m
                for m in session.scalars(
                    select(Measurement).where(Measurement.shoe_id.in_(case.expected["product_ids"]))
                )
            }
            verify_requested_numeric_facts(
                context, rows, case.expected["attributes"], case.expected["product_ids"]
            )
            for fact in context["facts"].values():
                if len(fact["product_ids"]) == 1 and (fact["product_ids"][0], fact["field"]) in rows:
                    row = rows[fact["product_ids"][0], fact["field"]]
                    if not equivalent(row.value, fact["value"]) or row.unit != fact["unit"]:
                        raise ValueError("reference_source_disagreement")
            # All requested facts, not merely one valid claim, form the completeness oracle.
            return dict(
                context=context,
                expected_output=dict(
                    response_type=case.expected["response_type"],
                    products=case.expected["product_ids"],
                    claims=list(context["facts"].values()),
                    required_evidence_ids=sorted(
                        set(context["required_fact_ids"])
                        | {key for key, fact in context["facts"].items() if len(fact["product_ids"]) == 1}
                    ),
                ),
            )
        if case.task == "retrieval" and case.expected["rule"] == "independent_sql_population":
            ids = sorted(reference_eligible(session, HardFilters.model_validate(inp.get("hard", {}))))
            return dict(
                expected_output=dict(eligible_ids=ids, eligible_count=len(ids), result_count=min(9, len(ids)))
            )
        if case.task == "pipeline":
            ids = sorted(reference_eligible(session, HardFilters.model_validate(case.expected["hard"])))
            return dict(
                expected_output=dict(
                    eligible_ids=ids,
                    eligible_count=len(ids),
                    result_count=min(9, len(ids)),
                    status=case.expected["status"],
                    hard=case.expected["hard"],
                    preferences=case.expected["preferences"],
                )
            )
        return dict(expected_output=case.expected)
    except MissingPrerequisite as error:
        return dict(unavailable=str(error))
    except ValueError:
        return dict(invalid="reference_preparation_failed")
