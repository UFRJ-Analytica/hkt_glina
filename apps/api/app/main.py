import os
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from typing import Annotated, Any
from uuid import UUID, uuid4

from fastapi import Cookie, Depends, FastAPI, Header, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException

from app.ai_explainer import DecisionExplanationView
from app.custom_policies import (
    CreateCustomPolicyCommand,
    CustomPolicyCatalogView,
    CustomPolicyRecordView,
    OpenCustomPolicyCaseCommand,
    OpenedCustomCaseView,
    SimulatePolicyCommand,
    SimulatePolicyComparisonView,
    list_custom_policies,
    open_custom_policy_case,
    register_custom_policy,
    simulate_policy_comparison,
)
from app.db import connect
from app.decisions import (
    AnalystFinalReviewCommand,
    ApproveMinorRepresentationCommand,
    CaseGovernanceView,
    OpenContestationCommand,
    PolicyCatalogView,
    ResolveContestationCommand,
    RevokeCaseCommand,
    approve_analyst_final_review,
    approve_minor_representation,
    evaluate_case_governance,
    explain_governance_decision,
    fast_forward_challenge_window,
    get_policy_catalog,
    open_case_contestation,
    read_case_governance,
    resolve_case_contestation,
    revoke_case_instruction,
    seed_family_b_case,
)
from app.demo_seed import ensure_demo_showcase_seeded
from app.evidence import (
    ANALYST_COOKIE,
    ANALYST_SESSION_SECONDS,
    AnalystCaseDetailView,
    AnalystProfileView,
    AnalystSessionStart,
    CaseSummaryView,
    EvidenceReviewCommand,
    EvidenceReviewResultView,
    EvidenceView,
    ExtractEvidenceCommand,
    SubmitEvidenceCommand,
    analyst_profile_view,
    clear_analyst_session,
    extract_case_evidence,
    list_analyst_cases,
    load_analyst_session,
    read_analyst_case,
    review_case_evidence,
    start_analyst_session,
    submit_complementary_evidence,
)
from app.fx_market import (
    CreateFxOfferCommand,
    FxMarketOverviewView,
    FxOrderView,
    ProposeFxMatchCommand,
    create_fx_offer,
    propose_fx_match,
    read_fx_market_overview,
    settle_fx_order,
)
from app.guardians import (
    GUARDIAN_COOKIE,
    GUARDIAN_SESSION_SECONDS,
    GuardianCaseDetailView,
    GuardianCaseSummaryView,
    GuardianConfirmationCommand,
    GuardianDivergenceCommand,
    GuardianProfileView,
    GuardianSessionStart,
    ReplaceGuardianCommand,
    clear_guardian_session,
    guardian_profile_view,
    list_guardian_cases,
    load_guardian_session,
    read_guardian_case,
    replace_case_guardian,
    report_guardian_divergence,
    start_guardian_session,
    submit_guardian_confirmation,
)
from app.legal_corpus import LegalCorpusView, get_legal_corpus_view
from app.ops import (
    OPS_COOKIE,
    OPS_SESSION_SECONDS,
    OpsCorrelatedEventView,
    OpsOverviewView,
    OpsProfileView,
    clear_ops_session,
    load_ops_session,
    ops_profile_view,
    read_correlated_event,
    read_ops_overview,
    start_ops_session,
)
from app.plans import (
    PlanError,
    activate_plan,
    load_session,
    reset_session,
    session_plan,
    start_session,
)
from app.schemas import Activation, ErrorResponse, Plan
from app.settlement import (
    BeneficiarySettlementOverview,
    ExecuteSettlementCommand,
    SettlementReceiptView,
    execute_simulated_settlement,
    read_beneficiary_settlement,
)
from app.succession import (
    BENEFICIARY_COOKIE,
    BENEFICIARY_SESSION_SECONDS,
    BeneficiaryView,
    CaseReport,
    CaseView,
    HolderRevokeCommand,
    RedeemInvitation,
    ReportEvent,
    read_beneficiary,
    read_case,
    redeem_invitation,
    reissue_invitation,
    report_case,
    revoke_case_by_holder,
)
from app.vault import (
    ChainVerificationView,
    ContractSimulationView,
    CreateAssetCommand,
    CreateVaultHeirCommand,
    SimulateContractCommand,
    VaultOverviewView,
    read_vault_overview,
    register_vault_asset,
    register_vault_heir,
    remove_vault_asset,
    remove_vault_heir,
    simulate_vault_contract,
    verify_vault_chain,
)

COOKIE = "continuum_demo"


def create_app(
    *,
    database_url: str | None = None,
    demo_mode: bool = False,
    secure_cookie: bool = False,
    auto_seed: bool = False,
) -> FastAPI:
    engine = connect(database_url) if demo_mode and database_url else None

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        if engine is not None and auto_seed:
            ensure_demo_showcase_seeded(engine)
        try:
            yield
        finally:
            if engine is not None:
                engine.dispose()

    app = FastAPI(title="Continuum API", version="0.1.0", lifespan=lifespan)

    @app.get("/healthz")
    def healthz() -> JSONResponse:
        if engine is not None:
            try:
                with engine.connect() as conn:
                    conn.execute(text("SELECT 1"))
            except SQLAlchemyError:
                return JSONResponse({"status": "degraded", "database": "unavailable"}, status_code=503)
        return JSONResponse({"status": "ok"}, headers={"Cache-Control": "no-store"})

    def error(exc: PlanError) -> JSONResponse:
        body = ErrorResponse(
            code=exc.code, message=exc.message, details=exc.details, correlation_id=str(uuid4())
        )
        return JSONResponse(
            body.model_dump(), status_code=exc.status, headers={"Cache-Control": "no-store"}
        )

    @app.exception_handler(PlanError)
    async def plan_error(_: Request, exc: PlanError) -> JSONResponse:
        return error(exc)

    @app.exception_handler(RequestValidationError)
    async def invalid_request(_: Request, __: RequestValidationError) -> JSONResponse:
        return error(PlanError(422, "INVALID_REQUEST", "Dados da requisição inválidos."))

    @app.exception_handler(HTTPException)
    async def http_error(_: Request, exc: HTTPException) -> JSONResponse:
        result = error(PlanError(exc.status_code, "HTTP_ERROR", str(exc.detail)))
        if exc.headers:
            result.headers.update(exc.headers)
        return result

    @app.exception_handler(SQLAlchemyError)
    async def database_failure(_: Request, __: SQLAlchemyError) -> JSONResponse:
        return error(PlanError(503, "DEMO_DATABASE_UNAVAILABLE", "Banco de dados indisponível."))

    if not demo_mode:
        return app

    def transaction() -> Iterator[Session]:
        if engine is None:
            raise PlanError(503, "DEMO_DATABASE_UNAVAILABLE", "Configure DATABASE_URL.")
        with Session(engine) as db:
            yield db

    DatabaseSession = Annotated[Session, Depends(transaction)]

    def require_demo_header(
        marker: Annotated[str | None, Header(alias="X-Continuum-Demo")] = None,
    ) -> None:
        if marker != "1":
            raise PlanError(403, "DEMO_HEADER_REQUIRED", "Cabeçalho de demonstração obrigatório.")

    failures: dict[int | str, dict[str, Any]] = {
        status: {"model": ErrorResponse} for status in (401, 403, 409, 422, 503)
    }
    case_failures = {**failures, 404: {"model": ErrorResponse}}

    @app.post(
        "/api/v1/demo/session",
        status_code=201,
        responses=failures,
        dependencies=[Depends(require_demo_header)],
    )
    def begin(
        response: Response,
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=COOKIE)] = None,
    ) -> Plan:
        with db.begin():
            active_token, session = start_session(db, token)
            plan = session_plan(session)
            expires_at = session.expires_at
        response.set_cookie(
            COOKIE,
            active_token,
            max_age=max(0, int((expires_at - datetime.now(UTC)).total_seconds())),
            httponly=True,
            secure=secure_cookie,
            samesite="strict",
            path="/api/v1",
        )
        response.headers["Cache-Control"] = "no-store"
        return plan

    @app.post(
        "/api/v1/demo/session/reset",
        status_code=201,
        responses=failures,
        dependencies=[Depends(require_demo_header)],
    )
    def reset_demo(
        response: Response,
        db: DatabaseSession,
    ) -> Plan:
        with db.begin():
            active_token, session = reset_session(db)
            plan = session_plan(session)
            expires_at = session.expires_at
        response.set_cookie(
            COOKIE,
            active_token,
            max_age=max(0, int((expires_at - datetime.now(UTC)).total_seconds())),
            httponly=True,
            secure=secure_cookie,
            samesite="strict",
            path="/api/v1",
        )
        response.headers["Cache-Control"] = "no-store"
        return plan

    @app.get("/api/v1/plans/demo", responses=failures)
    def get_plan(
        response: Response,
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=COOKIE)] = None,
    ) -> Plan:
        response.headers["Cache-Control"] = "no-store"
        return session_plan(load_session(db, token))

    @app.post(
        "/api/v1/plans/demo/activate",
        responses=failures,
        dependencies=[Depends(require_demo_header)],
    )
    def activate(
        command: Activation,
        response: Response,
        key: Annotated[UUID, Header(alias="Idempotency-Key")],
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=COOKIE)] = None,
    ) -> Plan:
        with db.begin():
            plan = activate_plan(db, token, str(key), command)
        response.headers["Cache-Control"] = "no-store"
        return plan

    @app.get("/api/v1/demo/succession-event", responses=case_failures)
    def get_succession_event(
        response: Response,
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=COOKIE)] = None,
    ) -> CaseView:
        response.headers["Cache-Control"] = "no-store"
        return read_case(db, token)

    @app.post(
        "/api/v1/demo/succession-event",
        status_code=201,
        responses=case_failures,
        dependencies=[Depends(require_demo_header)],
    )
    def post_succession_event(
        command: ReportEvent,
        response: Response,
        key: Annotated[UUID, Header(alias="Idempotency-Key")],
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=COOKIE)] = None,
    ) -> CaseReport:
        with db.begin():
            result = report_case(db, token, key, command)
        response.headers["Cache-Control"] = "no-store"
        return result

    @app.post(
        "/api/v1/demo/invitations/redeem",
        responses=case_failures,
        response_model_exclude_none=True,
        dependencies=[Depends(require_demo_header)],
    )
    def redeem(command: RedeemInvitation, response: Response, db: DatabaseSession) -> BeneficiaryView:
        with db.begin():
            token = redeem_invitation(db, command.token)
        response.set_cookie(
            BENEFICIARY_COOKIE,
            token,
            max_age=BENEFICIARY_SESSION_SECONDS,
            httponly=True,
            secure=secure_cookie,
            samesite="strict",
            path="/api/v1/demo/beneficiary",
        )
        response.headers["Cache-Control"] = "no-store"
        return BeneficiaryView()

    @app.get(
        "/api/v1/demo/beneficiary",
        responses=case_failures,
        response_model_exclude_none=True,
    )
    def get_beneficiary(
        response: Response,
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=BENEFICIARY_COOKIE)] = None,
    ) -> BeneficiaryView:
        response.headers["Cache-Control"] = "no-store"
        return read_beneficiary(db, token)

    @app.get("/api/v1/demo/beneficiary/settlement", responses=case_failures)
    def get_beneficiary_settlement(
        response: Response,
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=BENEFICIARY_COOKIE)] = None,
    ) -> BeneficiarySettlementOverview:
        response.headers["Cache-Control"] = "no-store"
        return read_beneficiary_settlement(db, token)

    @app.post(
        "/api/v1/demo/beneficiary/settlement",
        responses=case_failures,
        dependencies=[Depends(require_demo_header)],
    )
    def post_beneficiary_settlement(
        command: ExecuteSettlementCommand,
        response: Response,
        key: Annotated[UUID, Header(alias="Idempotency-Key")],
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=BENEFICIARY_COOKIE)] = None,
    ) -> SettlementReceiptView:
        with db.begin():
            receipt = execute_simulated_settlement(db, token, key, command)
        response.headers["Cache-Control"] = "no-store"
        return receipt

    @app.post(
        "/api/v1/demo/analyst/session",
        status_code=201,
        responses=failures,
        dependencies=[Depends(require_demo_header)],
    )
    def begin_analyst(
        response: Response,
        db: DatabaseSession,
        command: AnalystSessionStart | None = None,
    ) -> AnalystProfileView:
        selected = command.profile if command is not None else "analyst_clara"
        with db.begin():
            raw_token, session = start_analyst_session(db, selected)
            profile = analyst_profile_view(session)
        response.set_cookie(
            ANALYST_COOKIE,
            raw_token,
            max_age=ANALYST_SESSION_SECONDS,
            httponly=True,
            secure=secure_cookie,
            samesite="strict",
            path="/api/v1/demo/analyst",
        )
        response.headers["Cache-Control"] = "no-store"
        return profile

    @app.post(
        "/api/v1/demo/analyst/logout",
        status_code=204,
        responses=failures,
        dependencies=[Depends(require_demo_header)],
    )
    def end_analyst(
        response: Response,
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=ANALYST_COOKIE)] = None,
    ) -> Response:
        with db.begin():
            clear_analyst_session(db, token)
        response.delete_cookie(
            ANALYST_COOKIE,
            path="/api/v1/demo/analyst",
            httponly=True,
            secure=secure_cookie,
            samesite="strict",
        )
        response.headers["Cache-Control"] = "no-store"
        response.status_code = 204
        return response

    @app.get("/api/v1/demo/analyst/me", responses=failures)
    def get_analyst_me(
        response: Response,
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=ANALYST_COOKIE)] = None,
    ) -> AnalystProfileView:
        response.headers["Cache-Control"] = "no-store"
        return analyst_profile_view(load_analyst_session(db, token))

    @app.get("/api/v1/demo/analyst/cases", responses=failures)
    def get_analyst_cases(
        response: Response,
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=ANALYST_COOKIE)] = None,
    ) -> list[CaseSummaryView]:
        response.headers["Cache-Control"] = "no-store"
        return list_analyst_cases(db, token)

    @app.get("/api/v1/demo/analyst/cases/{case_id}", responses=case_failures)
    def get_analyst_case(
        case_id: UUID,
        response: Response,
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=ANALYST_COOKIE)] = None,
    ) -> AnalystCaseDetailView:
        response.headers["Cache-Control"] = "no-store"
        return read_analyst_case(db, token, case_id)

    @app.post(
        "/api/v1/demo/analyst/cases/{case_id}/evidences",
        status_code=201,
        responses=case_failures,
        dependencies=[Depends(require_demo_header)],
    )
    def post_complementary_evidence(
        case_id: UUID,
        command: SubmitEvidenceCommand,
        response: Response,
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=ANALYST_COOKIE)] = None,
    ) -> EvidenceView:
        with db.begin():
            evidence = submit_complementary_evidence(db, token, case_id, command)
        response.headers["Cache-Control"] = "no-store"
        return evidence

    @app.post(
        "/api/v1/demo/analyst/evidences/{evidence_id}/extract",
        responses=case_failures,
        dependencies=[Depends(require_demo_header)],
    )
    def post_extract_evidence(
        evidence_id: UUID,
        response: Response,
        db: DatabaseSession,
        command: ExtractEvidenceCommand | None = None,
        token: Annotated[str | None, Cookie(alias=ANALYST_COOKIE)] = None,
    ) -> EvidenceView:
        with db.begin():
            evidence = extract_case_evidence(
                db, token, evidence_id, command or ExtractEvidenceCommand()
            )
        response.headers["Cache-Control"] = "no-store"
        return evidence

    @app.post(
        "/api/v1/demo/analyst/evidences/{evidence_id}/review",
        responses=case_failures,
        dependencies=[Depends(require_demo_header)],
    )
    def post_review_evidence(
        evidence_id: UUID,
        command: EvidenceReviewCommand,
        response: Response,
        key: Annotated[UUID, Header(alias="Idempotency-Key")],
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=ANALYST_COOKIE)] = None,
    ) -> EvidenceReviewResultView:
        with db.begin():
            result = review_case_evidence(db, token, evidence_id, key, command)
        response.headers["Cache-Control"] = "no-store"
        return result

    @app.post(
        "/api/v1/demo/analyst/cases/{case_id}/guardians/replace",
        responses=case_failures,
        dependencies=[Depends(require_demo_header)],
    )
    def post_replace_guardian(
        case_id: UUID,
        command: ReplaceGuardianCommand,
        response: Response,
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=ANALYST_COOKIE)] = None,
    ) -> GuardianCaseDetailView:
        with db.begin():
            detail = replace_case_guardian(db, token, case_id, command)
        response.headers["Cache-Control"] = "no-store"
        return detail

    @app.get("/api/v1/demo/analyst/policies", responses=failures)
    def get_analyst_policies(
        response: Response,
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=ANALYST_COOKIE)] = None,
    ) -> PolicyCatalogView:
        load_analyst_session(db, token)
        response.headers["Cache-Control"] = "no-store"
        return get_policy_catalog()

    @app.post(
        "/api/v1/demo/analyst/scenarios/family-b",
        status_code=201,
        responses=case_failures,
        dependencies=[Depends(require_demo_header)],
    )
    def post_seed_family_b(
        response: Response,
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=ANALYST_COOKIE)] = None,
    ) -> CaseGovernanceView:
        with db.begin():
            view = seed_family_b_case(db, token)
        response.headers["Cache-Control"] = "no-store"
        return view

    @app.get("/api/v1/demo/analyst/cases/{case_id}/decision", responses=case_failures)
    def get_case_decision(
        case_id: UUID,
        response: Response,
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=ANALYST_COOKIE)] = None,
    ) -> CaseGovernanceView:
        response.headers["Cache-Control"] = "no-store"
        return read_case_governance(db, token, case_id)

    @app.post(
        "/api/v1/demo/analyst/cases/{case_id}/evaluate",
        responses=case_failures,
        dependencies=[Depends(require_demo_header)],
    )
    def post_evaluate_case(
        case_id: UUID,
        response: Response,
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=ANALYST_COOKIE)] = None,
    ) -> CaseGovernanceView:
        with db.begin():
            view = evaluate_case_governance(db, token, case_id)
        response.headers["Cache-Control"] = "no-store"
        return view

    @app.post(
        "/api/v1/demo/analyst/cases/{case_id}/fast-forward-window",
        responses=case_failures,
        dependencies=[Depends(require_demo_header)],
    )
    def post_fast_forward_window(
        case_id: UUID,
        response: Response,
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=ANALYST_COOKIE)] = None,
    ) -> CaseGovernanceView:
        with db.begin():
            view = fast_forward_challenge_window(db, token, case_id)
        response.headers["Cache-Control"] = "no-store"
        return view

    @app.post(
        "/api/v1/demo/analyst/cases/{case_id}/explain",
        responses=case_failures,
        dependencies=[Depends(require_demo_header)],
    )
    def post_explain_case(
        case_id: UUID,
        response: Response,
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=ANALYST_COOKIE)] = None,
    ) -> DecisionExplanationView:
        with db.begin():
            view = explain_governance_decision(db, token, case_id)
        response.headers["Cache-Control"] = "no-store"
        return view

    @app.post(
        "/api/v1/demo/analyst/cases/{case_id}/minor-representation",
        responses=case_failures,
        dependencies=[Depends(require_demo_header)],
    )
    def post_approve_minor(
        case_id: UUID,
        command: ApproveMinorRepresentationCommand,
        response: Response,
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=ANALYST_COOKIE)] = None,
    ) -> CaseGovernanceView:
        with db.begin():
            view = approve_minor_representation(db, token, case_id, command)
        response.headers["Cache-Control"] = "no-store"
        return view

    @app.post(
        "/api/v1/demo/analyst/cases/{case_id}/final-review",
        responses=case_failures,
        dependencies=[Depends(require_demo_header)],
    )
    def post_final_review(
        case_id: UUID,
        command: AnalystFinalReviewCommand,
        response: Response,
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=ANALYST_COOKIE)] = None,
    ) -> CaseGovernanceView:
        with db.begin():
            view = approve_analyst_final_review(db, token, case_id, command)
        response.headers["Cache-Control"] = "no-store"
        return view

    @app.post(
        "/api/v1/demo/analyst/cases/{case_id}/contestations",
        status_code=201,
        responses=case_failures,
        dependencies=[Depends(require_demo_header)],
    )
    def post_open_contestation(
        case_id: UUID,
        command: OpenContestationCommand,
        response: Response,
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=ANALYST_COOKIE)] = None,
    ) -> CaseGovernanceView:
        with db.begin():
            view = open_case_contestation(db, token, case_id, command)
        response.headers["Cache-Control"] = "no-store"
        return view

    @app.post(
        "/api/v1/demo/analyst/contestations/{contestation_id}/resolve",
        responses=case_failures,
        dependencies=[Depends(require_demo_header)],
    )
    def post_resolve_contestation(
        contestation_id: UUID,
        command: ResolveContestationCommand,
        response: Response,
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=ANALYST_COOKIE)] = None,
    ) -> CaseGovernanceView:
        with db.begin():
            view = resolve_case_contestation(db, token, contestation_id, command)
        response.headers["Cache-Control"] = "no-store"
        return view

    @app.post(
        "/api/v1/demo/analyst/cases/{case_id}/revoke",
        responses=case_failures,
        dependencies=[Depends(require_demo_header)],
    )
    def post_revoke_case(
        case_id: UUID,
        command: RevokeCaseCommand,
        response: Response,
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=ANALYST_COOKIE)] = None,
    ) -> CaseGovernanceView:
        with db.begin():
            view = revoke_case_instruction(db, token, case_id, command)
        response.headers["Cache-Control"] = "no-store"
        return view

    @app.post(
        "/api/v1/demo/guardian/session",
        status_code=201,
        responses=failures,
        dependencies=[Depends(require_demo_header)],
    )
    def begin_guardian(
        response: Response,
        db: DatabaseSession,
        command: GuardianSessionStart | None = None,
    ) -> GuardianProfileView:
        selected = command.profile if command is not None else "guardian_a1"
        with db.begin():
            raw_token, session = start_guardian_session(db, selected)
            profile = guardian_profile_view(session)
        response.set_cookie(
            GUARDIAN_COOKIE,
            raw_token,
            max_age=GUARDIAN_SESSION_SECONDS,
            httponly=True,
            secure=secure_cookie,
            samesite="strict",
            path="/api/v1/demo/guardian",
        )
        response.headers["Cache-Control"] = "no-store"
        return profile

    @app.post(
        "/api/v1/demo/guardian/logout",
        status_code=204,
        responses=failures,
        dependencies=[Depends(require_demo_header)],
    )
    def end_guardian(
        response: Response,
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=GUARDIAN_COOKIE)] = None,
    ) -> Response:
        with db.begin():
            clear_guardian_session(db, token)
        response.delete_cookie(
            GUARDIAN_COOKIE,
            path="/api/v1/demo/guardian",
            httponly=True,
            secure=secure_cookie,
            samesite="strict",
        )
        response.headers["Cache-Control"] = "no-store"
        response.status_code = 204
        return response

    @app.get("/api/v1/demo/guardian/me", responses=failures)
    def get_guardian_me(
        response: Response,
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=GUARDIAN_COOKIE)] = None,
    ) -> GuardianProfileView:
        response.headers["Cache-Control"] = "no-store"
        return guardian_profile_view(load_guardian_session(db, token))

    @app.get("/api/v1/demo/guardian/cases", responses=failures)
    def get_guardian_cases(
        response: Response,
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=GUARDIAN_COOKIE)] = None,
    ) -> list[GuardianCaseSummaryView]:
        response.headers["Cache-Control"] = "no-store"
        return list_guardian_cases(db, token)

    @app.get("/api/v1/demo/guardian/cases/{case_id}", responses=case_failures)
    def get_guardian_case(
        case_id: UUID,
        response: Response,
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=GUARDIAN_COOKIE)] = None,
    ) -> GuardianCaseDetailView:
        response.headers["Cache-Control"] = "no-store"
        return read_guardian_case(db, token, case_id)

    @app.post(
        "/api/v1/demo/guardian/cases/{case_id}/confirmations",
        responses=case_failures,
        dependencies=[Depends(require_demo_header)],
    )
    def post_guardian_confirmation(
        case_id: UUID,
        command: GuardianConfirmationCommand,
        response: Response,
        key: Annotated[UUID, Header(alias="Idempotency-Key")],
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=GUARDIAN_COOKIE)] = None,
    ) -> GuardianCaseDetailView:
        with db.begin():
            detail = submit_guardian_confirmation(db, token, case_id, key, command)
        response.headers["Cache-Control"] = "no-store"
        return detail

    @app.post(
        "/api/v1/demo/guardian/cases/{case_id}/contestations",
        status_code=201,
        responses=case_failures,
        dependencies=[Depends(require_demo_header)],
    )
    def post_guardian_divergence(
        case_id: UUID,
        command: GuardianDivergenceCommand,
        response: Response,
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=GUARDIAN_COOKIE)] = None,
    ) -> GuardianCaseDetailView:
        with db.begin():
            detail = report_guardian_divergence(db, token, case_id, command)
        response.headers["Cache-Control"] = "no-store"
        return detail

    @app.post(
        "/api/v1/demo/ops/session",
        status_code=201,
        responses=failures,
        dependencies=[Depends(require_demo_header)],
    )
    def begin_ops(response: Response, db: DatabaseSession) -> OpsProfileView:
        with db.begin():
            raw_token, session = start_ops_session(db)
            profile = ops_profile_view(session)
        response.set_cookie(
            OPS_COOKIE,
            raw_token,
            max_age=OPS_SESSION_SECONDS,
            httponly=True,
            secure=secure_cookie,
            samesite="strict",
            path="/api/v1/demo/ops",
        )
        response.headers["Cache-Control"] = "no-store"
        return profile

    @app.post(
        "/api/v1/demo/ops/logout",
        status_code=204,
        responses=failures,
        dependencies=[Depends(require_demo_header)],
    )
    def end_ops(
        response: Response,
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=OPS_COOKIE)] = None,
    ) -> Response:
        with db.begin():
            clear_ops_session(db, token)
        response.delete_cookie(
            OPS_COOKIE,
            path="/api/v1/demo/ops",
            httponly=True,
            secure=secure_cookie,
            samesite="strict",
        )
        response.headers["Cache-Control"] = "no-store"
        response.status_code = 204
        return response

    @app.get("/api/v1/demo/ops/me", responses=failures)
    def get_ops_me(
        response: Response,
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=OPS_COOKIE)] = None,
    ) -> OpsProfileView:
        response.headers["Cache-Control"] = "no-store"
        return ops_profile_view(load_ops_session(db, token))

    @app.get("/api/v1/demo/ops/overview", responses=failures)
    def get_ops_overview(
        response: Response,
        db: DatabaseSession,
        organization_id: str | None = None,
        token: Annotated[str | None, Cookie(alias=OPS_COOKIE)] = None,
    ) -> OpsOverviewView:
        response.headers["Cache-Control"] = "no-store"
        return read_ops_overview(db, token, organization_id=organization_id)

    @app.get("/api/v1/demo/ops/events/{correlation_id}", responses=case_failures)
    def get_ops_correlated_event(
        correlation_id: str,
        response: Response,
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=OPS_COOKIE)] = None,
    ) -> OpsCorrelatedEventView:
        response.headers["Cache-Control"] = "no-store"
        return read_correlated_event(db, token, correlation_id)

    @app.get("/api/v1/legal/corpus", responses=failures)
    def get_legal_corpus(
        response: Response,
        query: str | None = None,
        asset_class: str | None = None,
    ) -> LegalCorpusView:
        response.headers["Cache-Control"] = "no-store"
        return get_legal_corpus_view(query=query, asset_class=asset_class)

    @app.get("/api/v1/vault/overview", responses=failures)
    def get_vault_overview(
        response: Response,
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=COOKIE)] = None,
    ) -> VaultOverviewView:
        with db.begin():
            session = load_session(db, token)
            overview = read_vault_overview(db, session)
        response.headers["Cache-Control"] = "no-store"
        return overview

    @app.post(
        "/api/v1/vault/assets",
        status_code=201,
        responses=failures,
        dependencies=[Depends(require_demo_header)],
    )
    def post_vault_asset(
        command: CreateAssetCommand,
        response: Response,
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=COOKIE)] = None,
    ) -> VaultOverviewView:
        with db.begin():
            session = load_session(db, token)
            overview = register_vault_asset(db, session, command)
        response.headers["Cache-Control"] = "no-store"
        return overview

    @app.delete(
        "/api/v1/vault/assets/{asset_id}",
        responses=case_failures,
        dependencies=[Depends(require_demo_header)],
    )
    def delete_vault_asset(
        asset_id: UUID,
        response: Response,
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=COOKIE)] = None,
    ) -> VaultOverviewView:
        with db.begin():
            session = load_session(db, token)
            overview = remove_vault_asset(db, session, asset_id)
        response.headers["Cache-Control"] = "no-store"
        return overview

    @app.post(
        "/api/v1/vault/heirs",
        status_code=201,
        responses=failures,
        dependencies=[Depends(require_demo_header)],
    )
    def post_vault_heir(
        command: CreateVaultHeirCommand,
        response: Response,
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=COOKIE)] = None,
    ) -> VaultOverviewView:
        with db.begin():
            session = load_session(db, token)
            overview = register_vault_heir(db, session, command)
        response.headers["Cache-Control"] = "no-store"
        return overview

    @app.delete(
        "/api/v1/vault/heirs/{heir_id}",
        responses=case_failures,
        dependencies=[Depends(require_demo_header)],
    )
    def delete_vault_heir(
        heir_id: str,
        response: Response,
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=COOKIE)] = None,
    ) -> VaultOverviewView:
        with db.begin():
            session = load_session(db, token)
            overview = remove_vault_heir(db, session, heir_id)
        response.headers["Cache-Control"] = "no-store"
        return overview

    @app.post(
        "/api/v1/vault/verify-chain",
        responses=failures,
        dependencies=[Depends(require_demo_header)],
    )
    def post_vault_verify_chain(
        response: Response,
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=COOKIE)] = None,
    ) -> ChainVerificationView:
        with db.begin():
            session = load_session(db, token)
            verification = verify_vault_chain(db, session)
        response.headers["Cache-Control"] = "no-store"
        return verification

    @app.post(
        "/api/v1/vault/simulate-contract",
        responses=failures,
        dependencies=[Depends(require_demo_header)],
    )
    def post_vault_simulate_contract(
        command: SimulateContractCommand,
        response: Response,
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=COOKIE)] = None,
    ) -> ContractSimulationView:
        with db.begin():
            session = load_session(db, token)
            simulation = simulate_vault_contract(db, session, command)
        response.headers["Cache-Control"] = "no-store"
        return simulation

    @app.post(
        "/api/v1/demo/succession-event/revoke",
        responses=case_failures,
        dependencies=[Depends(require_demo_header)],
    )
    def post_holder_revoke_event(
        command: HolderRevokeCommand,
        response: Response,
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=COOKIE)] = None,
    ) -> CaseView:
        with db.begin():
            result = revoke_case_by_holder(db, token, command)
        response.headers["Cache-Control"] = "no-store"
        return result

    @app.post(
        "/api/v1/demo/succession-event/reissue-invitation",
        responses=case_failures,
        dependencies=[Depends(require_demo_header)],
    )
    def post_reissue_invitation(
        response: Response,
        db: DatabaseSession,
        token: Annotated[str | None, Cookie(alias=COOKIE)] = None,
    ) -> CaseReport:
        with db.begin():
            result = reissue_invitation(db, token)
        response.headers["Cache-Control"] = "no-store"
        return result

    @app.get("/api/v1/demo/policies/custom", responses=failures)
    def get_custom_policies(
        response: Response,
        db: DatabaseSession,
    ) -> CustomPolicyCatalogView:
        response.headers["Cache-Control"] = "no-store"
        return list_custom_policies(db)

    @app.post(
        "/api/v1/demo/policies/custom",
        status_code=201,
        responses=failures,
        dependencies=[Depends(require_demo_header)],
    )
    def post_custom_policy(
        command: CreateCustomPolicyCommand,
        response: Response,
        db: DatabaseSession,
    ) -> CustomPolicyRecordView:
        with db.begin():
            created = register_custom_policy(db, command)
        response.headers["Cache-Control"] = "no-store"
        return created

    @app.post(
        "/api/v1/demo/policies/custom/simulate",
        responses=failures,
        dependencies=[Depends(require_demo_header)],
    )
    def post_simulate_custom_policy(
        command: SimulatePolicyCommand,
        response: Response,
        db: DatabaseSession,
    ) -> SimulatePolicyComparisonView:
        response.headers["Cache-Control"] = "no-store"
        return simulate_policy_comparison(db, command)

    @app.post(
        "/api/v1/demo/policies/custom/open-case",
        status_code=201,
        responses=failures,
        dependencies=[Depends(require_demo_header)],
    )
    def post_open_custom_policy_case(
        command: OpenCustomPolicyCaseCommand,
        response: Response,
        db: DatabaseSession,
    ) -> OpenedCustomCaseView:
        with db.begin():
            opened = open_custom_policy_case(db, command)
        response.headers["Cache-Control"] = "no-store"
        return opened

    @app.get("/api/v1/demo/market09/overview", responses=failures)
    def get_market09_overview(
        response: Response,
        db: DatabaseSession,
    ) -> FxMarketOverviewView:
        with db.begin():
            overview = read_fx_market_overview(db)
        response.headers["Cache-Control"] = "no-store"
        return overview

    @app.post(
        "/api/v1/demo/market09/offers",
        status_code=201,
        responses=failures,
        dependencies=[Depends(require_demo_header)],
    )
    def post_market09_offer(
        command: CreateFxOfferCommand,
        response: Response,
        db: DatabaseSession,
    ) -> FxOrderView:
        with db.begin():
            order = create_fx_offer(db, command)
        response.headers["Cache-Control"] = "no-store"
        return order

    @app.post(
        "/api/v1/demo/market09/offers/{order_id}/propose",
        responses=case_failures,
        dependencies=[Depends(require_demo_header)],
    )
    def post_market09_propose(
        order_id: UUID,
        command: ProposeFxMatchCommand,
        response: Response,
        db: DatabaseSession,
    ) -> FxOrderView:
        with db.begin():
            order = propose_fx_match(db, order_id, command)
        response.headers["Cache-Control"] = "no-store"
        return order

    @app.post(
        "/api/v1/demo/market09/offers/{order_id}/settle",
        responses=case_failures,
        dependencies=[Depends(require_demo_header)],
    )
    def post_market09_settle(
        order_id: UUID,
        response: Response,
        db: DatabaseSession,
        key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
    ) -> FxOrderView:
        with db.begin():
            order = settle_fx_order(db, order_id, idempotency_key=key)
        response.headers["Cache-Control"] = "no-store"
        return order

    return app


app = create_app(
    database_url=os.getenv("DATABASE_URL"),
    demo_mode=os.getenv("DEMO_MODE") == "1",
    secure_cookie=os.getenv("DEMO_COOKIE_SECURE") == "1",
    auto_seed=os.getenv("DEMO_AUTO_SEED") == "1",
)
