from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from paisaback.actions.executor import execute_action
from paisaback.config_loader import load_yaml
from paisaback.diagnose.classifier import LLMClient, NullLLMClient, classify_failure
from paisaback.domain.models import ActionType, Customer, Failure, FailureState
from paisaback.guardrails.checker import ActionProposal, Allow, GuardrailChecker
from paisaback.policy.engine import DecisionContext, decide
from paisaback.razorpay_adapter.client import RazorpayAdapter
from paisaback.state.machine import StateMachine
from paisaback.state.store import Store


def _evt(store: Store, failure_id: str, stage: str, actor: str, detail: dict) -> None:
    store.add_audit(
        event_id=str(uuid4()),
        failure_id=failure_id,
        stage=stage,
        actor=actor,
        detail=detail,
        at=datetime.now(UTC).isoformat(),
    )


def run_pipeline(
    failure: Failure,
    customer: Customer,
    store: Store,
    adapter: RazorpayAdapter,
    llm_client: LLMClient | None = None,
    policy_cfg: dict | None = None,
    compliance_cfg: dict | None = None,
) -> dict:
    policy_conf = policy_cfg or load_yaml("config/policy.yaml")
    compliance_conf = compliance_cfg or load_yaml("config/compliance.yaml")
    llm = llm_client or NullLLMClient()

    store.save_failure(failure.id, failure.state.value, failure.amount_paise, {"source": failure.source.value})
    _evt(store, failure.id, "DETECT", "pipeline", {"source": failure.source.value})
    failure.state = StateMachine.transition(failure.state, FailureState.DIAGNOSED)

    diagnosis = classify_failure(failure, llm_client=llm)
    _evt(
        store,
        failure.id,
        "DIAGNOSE",
        diagnosis.classifier,
        {"class": diagnosis.failure_class.value, "confidence": str(diagnosis.confidence)},
    )
    failure.state = StateMachine.transition(failure.state, FailureState.DECIDED)

    decision = decide(
        failure=failure,
        customer=customer,
        history_attempts=failure.attempt_count,
        context=DecisionContext(
            failure_class=diagnosis.failure_class,
            recovery_probability=max(diagnosis.confidence, 0.1),
            contact_cost_paise=policy_conf["economic"]["contact_cost_paise"],
            expected_recovery_multiplier=policy_conf["economic"][
                "minimum_expected_value_multiplier"
            ],
            now=datetime.now(UTC),
            max_attempts=compliance_conf["retry"]["max_attempts_per_failure"],
        ),
        policy_cfg=policy_conf,
    )
    _evt(
        store,
        failure.id,
        "DECIDE",
        "policy",
        {
            "intervention": decision.intervention.value,
            "reason": decision.reason_code.value,
            "rules": decision.rule_ids,
        },
    )

    proposal = ActionProposal(
        action_type=decision.intervention,
        failure_class=diagnosis.failure_class,
        attempt_no=failure.attempt_count + 1,
        schedule_at=decision.schedule_at or datetime.now(UTC),
        idempotency_key=f"{failure.id}:{decision.intervention.value}:{failure.attempt_count + 1}",
        message_text="Hi from Merchant. Please complete payment. Reply STOP to opt out.",
    )
    checker = GuardrailChecker(compliance_conf)
    guard = checker.check(
        failure=failure,
        customer=customer,
        proposal=proposal,
        contacts_last_7d=failure.attempt_count,
        mandate_attempts=failure.attempt_count,
    )
    _evt(store, failure.id, "GUARDRAIL", "guardrails", {"result": type(guard).__name__})

    if not isinstance(guard, Allow):
        if type(guard).__name__ == "NeedsApproval":
            store.add_approval(
                f"appr_{failure.id}", failure.id, decision.intervention.value, "Amount threshold"
            )
            failure.state = StateMachine.transition(failure.state, FailureState.ACTION_TAKEN)
            failure.state = StateMachine.transition(failure.state, FailureState.ESCALATED)
            _evt(store, failure.id, "OUTCOME", "pipeline", {"status": "needs_approval"})
            return {"status": "NEEDS_APPROVAL", "decision": decision.model_dump()}
        failure.state = StateMachine.transition(failure.state, FailureState.ABANDONED)
        _evt(store, failure.id, "OUTCOME", "pipeline", {"status": "blocked"})
        return {"status": "BLOCKED", "decision": decision.model_dump()}

    link_url = ""
    if decision.intervention in {
        ActionType.SEND_PAYMENT_LINK,
        ActionType.SWITCH_METHOD_LINK,
    }:
        link = adapter.create_payment_link(
            reference_id=proposal.idempotency_key.replace(":", "_"),
            amount_paise=failure.amount_paise,
        )
        link_url = link.short_url
    failure.state = StateMachine.transition(failure.state, FailureState.ACTION_TAKEN)
    result = execute_action(
        store=store,
        failure=failure,
        customer=customer,
        action=decision.intervention,
        attempt_no=proposal.attempt_no,
        idempotency_key=proposal.idempotency_key,
        payment_link=link_url,
        compliance_cfg={
            **compliance_conf,
            "tone_ladder": policy_conf.get("tone_ladder", ["polite"]),
        },
    )
    _evt(store, failure.id, "ACT", "actions", {"status": result.status, "detail": result.detail})

    if decision.intervention.value in {"ABANDON", "ESCALATE_HUMAN"}:
        failure.state = StateMachine.transition(
            failure.state,
            FailureState.ESCALATED
            if decision.intervention.value == "ESCALATE_HUMAN"
            else FailureState.ABANDONED,
        )
    else:
        failure.state = StateMachine.transition(failure.state, FailureState.AWAITING_CUSTOMER)
    _evt(store, failure.id, "OUTCOME", "pipeline", {"final_state": failure.state.value})
    return {
        "status": result.status,
        "decision": decision.model_dump(),
        "final_state": failure.state.value,
    }


def run(
    failure: Failure,
    customer: Customer,
    store: Store,
    adapter: RazorpayAdapter,
    llm_client: LLMClient | None = None,
) -> dict:
    return run_pipeline(failure, customer, store, adapter, llm_client)
