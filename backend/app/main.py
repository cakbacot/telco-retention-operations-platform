"""Aplikasi utama FastAPI RetainOps: autentikasi RBAC, prediksi PyTorch, antrean pelanggan, kasus retensi, dan audit log."""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Body, Depends, FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .config import Settings, load_settings
from .db import get_connection, init_db
from .model_service import ChurnModel
from .repositories import (
    customer_row_to_feature_dict,
    get_user_by_id,
    get_user_by_username,
    insert_assessment,
    list_users,
    log_audit,
    query_customers_with_latest_score,
    upsert_customer,
    utc_now,
)
from .schemas import (
    AuditLogOut,
    BatchItem,
    CaseCreateRequest,
    CaseUpdateRequest,
    CustomerInput,
    CustomerRecord,
    CustomerUpsertRequest,
    DashboardSummary,
    LoginRequest,
    LoginResponse,
    PredictionOutput,
    RetentionCaseOut,
    UserCreateRequest,
    UserStatusUpdate,
    UserSummary,
)
from .security import create_access_token, decode_access_token, hash_password, verify_password
from .seed import seed_database
from .services import (
    compute_dashboard_summary,
    create_retention_case,
    export_customers_csv,
    get_case_detail,
    list_audit_logs,
    list_cases,
    process_csv_batch,
    score_feature_row,
    update_retention_case,
)

FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"
SAMPLE_CSV_PATH = Path(__file__).resolve().parent.parent / "sample_data" / "sample_batch_customers.csv"


class CsvBatchRequest(BaseModel):
    csv_text: str = Field(min_length=10, description="Isi teks CSV lengkap beserta baris header")
    persist_customers: bool = Field(
        default=False,
        description="Simpan/perbarui profil pelanggan ke database (hanya role lead atau admin)",
    )


def create_app(custom_settings: Settings | None = None) -> FastAPI:
    cfg = custom_settings or load_settings()
    model = ChurnModel(cfg.model_path)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        init_db(cfg.database_path)
        if cfg.auto_seed:
            seed_database(cfg.database_path, cfg.model_path, force_reset=False)
        yield

    application = FastAPI(
        title=cfg.app_title,
        version="2.0.0",
        description="REST API operasional retensi pelanggan telekomunikasi berbasis model PyTorch (.pth), SQLite, dan RBAC.",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    def get_current_user(authorization: str | None = Header(default=None)) -> dict:
        if not authorization or not authorization.lower().startswith("bearer "):
            raise HTTPException(status_code=401, detail="Autentikasi diperlukan (Bearer token tidak ditemukan).")
        token = authorization.split(" ", 1)[1].strip()
        payload = decode_access_token(token, cfg.secret_key)
        if not payload:
            raise HTTPException(status_code=401, detail="Token sesi tidak valid atau telah kedaluwarsa.")
        with get_connection(cfg.database_path) as conn:
            row = get_user_by_id(conn, int(payload["sub"]))
            if not row or not row["is_active"]:
                raise HTTPException(status_code=401, detail="Akun pengguna tidak ditemukan atau telah dinonaktifkan.")
            return {
                "id": int(row["id"]),
                "username": row["username"],
                "full_name": row["full_name"],
                "role": row["role"],
                "is_active": bool(row["is_active"]),
                "created_at": row["created_at"],
            }

    def require_roles(*roles: str):
        def _checker(user: dict = Depends(get_current_user)) -> dict:
            if user["role"] not in roles:
                raise HTTPException(
                    status_code=403,
                    detail=f"Akses ditolak. Peran '{user['role']}' tidak memiliki izin untuk operasi ini.",
                )
            return user

        return _checker

    # ---------- Infrastruktur & Autentikasi ----------
    @application.get("/api/health")
    def health() -> dict:
        init_db(cfg.database_path)
        with get_connection(cfg.database_path) as conn:
            conn.execute("SELECT 1").fetchone()
        return {"status": "ok", "model": cfg.model_path.name, "database": "connected"}

    @application.post("/api/auth/login", response_model=LoginResponse)
    def login(body: LoginRequest) -> LoginResponse:
        init_db(cfg.database_path)
        with get_connection(cfg.database_path) as conn:
            row = get_user_by_username(conn, body.username.strip())
            if not row or not verify_password(body.password, row["password_hash"]):
                log_audit(conn, row["id"] if row else None, "AUTH_FAILED", "user", body.username, {})
                raise HTTPException(status_code=401, detail="Username atau password tidak sesuai.")
            if not row["is_active"]:
                log_audit(conn, int(row["id"]), "AUTH_BLOCKED_INACTIVE", "user", body.username, {})
                raise HTTPException(status_code=403, detail="Akun telah dinonaktifkan oleh administrator.")
            token = create_access_token(
                int(row["id"]), row["username"], row["role"], cfg.secret_key, cfg.token_ttl_hours
            )
            log_audit(conn, int(row["id"]), "AUTH_LOGIN", "user", row["username"], {"role": row["role"]})
            user_out = UserSummary(
                id=int(row["id"]),
                username=row["username"],
                full_name=row["full_name"],
                role=row["role"],
                is_active=bool(row["is_active"]),
                created_at=row["created_at"],
            )
            return LoginResponse(access_token=token, user=user_out)

    @application.get("/api/auth/me", response_model=UserSummary)
    def me(user: dict = Depends(get_current_user)) -> UserSummary:
        return UserSummary(**user)

    # ---------- Model & Dashboard ----------
    @application.get("/api/model-info")
    def model_info(_: dict = Depends(get_current_user)) -> dict:
        return {
            "model_file": cfg.model_path.name,
            "feature_count": len(model.feature_names),
            "metrics": model.metrics,
            "hyperparameters": model.hyperparameters,
            "risk_thresholds": {"low_max": 0.35, "medium_max": 0.65},
        }

    @application.get("/api/dashboard/summary", response_model=DashboardSummary)
    def dashboard_summary(_: dict = Depends(get_current_user)) -> DashboardSummary:
        with get_connection(cfg.database_path) as conn:
            return DashboardSummary(**compute_dashboard_summary(conn))

    # ---------- Prediksi Tunggal & Batch ----------
    @application.post("/api/predict", response_model=PredictionOutput)
    def predict_single(
        customer: CustomerInput,
        user: dict = Depends(get_current_user),
    ) -> PredictionOutput:
        scored = score_feature_row(model, customer.model_dump())
        with get_connection(cfg.database_path) as conn:
            aid = insert_assessment(
                conn,
                None,
                user["id"],
                "manual",
                scored["churn_probability"],
                scored["prediction"],
                scored["risk_category"],
                scored["top_factors"],
                scored["snapshot"],
            )
            log_audit(
                conn,
                user["id"],
                "PREDICT_SINGLE",
                "churn_assessment",
                str(aid),
                {"risk": scored["risk_category"], "probability": scored["churn_probability"]},
            )
        return PredictionOutput(
            assessment_id=aid,
            churn_probability=scored["churn_probability"],
            prediction=scored["prediction"],
            risk_category=scored["risk_category"],
            recommended_offer=scored["recommended_offer"],
            top_factors=scored["top_factors"],
        )

    @application.post("/api/predict/batch", response_model=list[BatchItem])
    def predict_batch_json(
        customers: list[CustomerInput] = Body(...),
        user: dict = Depends(get_current_user),
    ) -> list[BatchItem]:
        if not 1 <= len(customers) <= cfg.max_batch_rows:
            raise HTTPException(status_code=422, detail=f"Jumlah pelanggan harus antara 1 hingga {cfg.max_batch_rows}.")
        items: list[BatchItem] = []
        with get_connection(cfg.database_path) as conn:
            for idx, cust in enumerate(customers):
                scored = score_feature_row(model, cust.model_dump())
                aid = insert_assessment(
                    conn,
                    None,
                    user["id"],
                    "batch_json",
                    scored["churn_probability"],
                    scored["prediction"],
                    scored["risk_category"],
                    scored["top_factors"],
                    scored["snapshot"],
                )
                items.append(
                    BatchItem(
                        index=idx,
                        assessment_id=aid,
                        churn_probability=scored["churn_probability"],
                        prediction=scored["prediction"],
                        risk_category=scored["risk_category"],
                        recommended_offer=scored["recommended_offer"],
                        top_factors=scored["top_factors"],
                    )
                )
            log_audit(conn, user["id"], "PREDICT_BATCH_JSON", "churn_assessment", None, {"rows": len(items)})
        return sorted(items, key=lambda x: x.churn_probability, reverse=True)

    @application.post("/api/batch/csv", response_model=list[BatchItem])
    def predict_batch_csv(
        body: CsvBatchRequest,
        user: dict = Depends(get_current_user),
    ) -> list[BatchItem]:
        if body.persist_customers and user["role"] not in {"admin", "lead"}:
            raise HTTPException(
                status_code=403,
                detail="Hanya Retention Lead atau Admin yang dapat menyimpan hasil impor CSV ke direktori pelanggan.",
            )
        with get_connection(cfg.database_path) as conn:
            rows = process_csv_batch(
                conn, model, user, body.csv_text, body.persist_customers, cfg.max_batch_rows
            )
            return [BatchItem(**r) for r in rows]

    @application.get("/api/batch/sample.csv", response_class=PlainTextResponse)
    def download_sample_csv(_: dict = Depends(get_current_user)) -> PlainTextResponse:
        if SAMPLE_CSV_PATH.exists():
            content = SAMPLE_CSV_PATH.read_text(encoding="utf-8")
        else:
            content = (
                "customer_code,full_name,gender,SeniorCitizen,Partner,Dependents,tenure,PhoneService,"
                "MultipleLines,InternetService,OnlineSecurity,OnlineBackup,DeviceProtection,TechSupport,"
                "StreamingTV,StreamingMovies,Contract,PaperlessBilling,PaymentMethod,MonthlyCharges,TotalCharges\n"
                "BATCH-2001,Prasetyo Adi,Male,No,No,No,2,Yes,No,Fiber optic,No,No,No,No,Yes,No,"
                "Month-to-month,Yes,Electronic check,82.40,164.80\n"
            )
        return PlainTextResponse(
            content=content,
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=sample_batch_customers.csv"},
        )

    # ---------- Direktori & Antrean Pelanggan ----------
    @application.get("/api/customers", response_model=list[CustomerRecord])
    def get_customers(
        q: str = Query(default="", max_length=80),
        risk: str = Query(default="", pattern=r"^(|Rendah|Sedang|Tinggi)$"),
        contract: str = Query(default="", pattern=r"^(|Month-to-month|One year|Two year)$"),
        _: dict = Depends(get_current_user),
    ) -> list[CustomerRecord]:
        with get_connection(cfg.database_path) as conn:
            rows = query_customers_with_latest_score(conn, search=q, risk=risk, contract=contract)
            return [CustomerRecord(**r) for r in rows]

    @application.get("/api/customers/export.csv", response_class=PlainTextResponse)
    def export_customers(
        risk: str = Query(default="", pattern=r"^(|Rendah|Sedang|Tinggi)$"),
        contract: str = Query(default="", pattern=r"^(|Month-to-month|One year|Two year)$"),
        user: dict = Depends(get_current_user),
    ) -> PlainTextResponse:
        with get_connection(cfg.database_path) as conn:
            csv_data = export_customers_csv(conn, risk=risk, contract=contract)
            log_audit(conn, user["id"], "EXPORT_CSV", "customer", None, {"risk": risk, "contract": contract})
        return PlainTextResponse(
            content=csv_data,
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=customer_risk_queue.csv"},
        )

    @application.post("/api/customers", response_model=CustomerRecord, status_code=201)
    def create_or_update_customer(
        body: CustomerUpsertRequest,
        user: dict = Depends(require_roles("admin", "lead")),
    ) -> CustomerRecord:
        feat = body.model_dump(exclude={"customer_code", "full_name"})
        scored = score_feature_row(model, feat)
        with get_connection(cfg.database_path) as conn:
            cid = upsert_customer(conn, body.customer_code, body.full_name, scored["snapshot"])
            insert_assessment(
                conn,
                cid,
                user["id"],
                "customer_eval",
                scored["churn_probability"],
                scored["prediction"],
                scored["risk_category"],
                scored["top_factors"],
                scored["snapshot"],
            )
            log_audit(
                conn,
                user["id"],
                "CUSTOMER_UPSERTED",
                "customer",
                body.customer_code,
                {"risk": scored["risk_category"]},
            )
            matches = [c for c in query_customers_with_latest_score(conn, search=body.customer_code) if c["id"] == cid]
            return CustomerRecord(**matches[0])

    @application.post("/api/customers/{customer_id}/assess", response_model=PredictionOutput)
    def reassess_customer(
        customer_id: int,
        user: dict = Depends(get_current_user),
    ) -> PredictionOutput:
        with get_connection(cfg.database_path) as conn:
            cust = conn.execute("SELECT * FROM customers WHERE id = ?", (customer_id,)).fetchone()
            if not cust:
                raise HTTPException(status_code=404, detail="Pelanggan tidak ditemukan.")
            feat = customer_row_to_feature_dict(cust)
            scored = score_feature_row(model, feat)
            aid = insert_assessment(
                conn,
                customer_id,
                user["id"],
                "customer_eval",
                scored["churn_probability"],
                scored["prediction"],
                scored["risk_category"],
                scored["top_factors"],
                scored["snapshot"],
            )
            log_audit(conn, user["id"], "CUSTOMER_REASSESSED", "customer", cust["customer_code"], {"assessment_id": aid})
        return PredictionOutput(
            assessment_id=aid,
            churn_probability=scored["churn_probability"],
            prediction=scored["prediction"],
            risk_category=scored["risk_category"],
            recommended_offer=scored["recommended_offer"],
            top_factors=scored["top_factors"],
        )

    # ---------- Kasus Retensi ----------
    @application.get("/api/cases", response_model=list[RetentionCaseOut])
    def get_cases(
        status: str = Query(default="", pattern=r"^(|Open|Contacted|Offer Sent|Retained|Churned)$"),
        priority: str = Query(default="", pattern=r"^(|Low|Medium|High)$"),
        _: dict = Depends(get_current_user),
    ) -> list[RetentionCaseOut]:
        with get_connection(cfg.database_path) as conn:
            return [RetentionCaseOut(**c) for c in list_cases(conn, status=status, priority=priority)]

    @application.get("/api/cases/{case_id}", response_model=RetentionCaseOut)
    def get_single_case(case_id: int, _: dict = Depends(get_current_user)) -> RetentionCaseOut:
        with get_connection(cfg.database_path) as conn:
            return RetentionCaseOut(**get_case_detail(conn, case_id))

    @application.post("/api/cases", response_model=RetentionCaseOut, status_code=201)
    def open_case(body: CaseCreateRequest, user: dict = Depends(get_current_user)) -> RetentionCaseOut:
        if body.assigned_to is not None and user["role"] == "agent" and body.assigned_to != user["id"]:
            raise HTTPException(status_code=403, detail="Agent tidak dapat menugaskan kasus ke petugas lain.")
        with get_connection(cfg.database_path) as conn:
            created = create_retention_case(
                conn,
                model,
                user,
                body.customer_id,
                body.assigned_to,
                body.priority,
                body.recommended_offer,
                body.note,
            )
            return RetentionCaseOut(**created)

    @application.patch("/api/cases/{case_id}", response_model=RetentionCaseOut)
    def patch_case(
        case_id: int,
        body: CaseUpdateRequest,
        user: dict = Depends(get_current_user),
    ) -> RetentionCaseOut:
        with get_connection(cfg.database_path) as conn:
            updated = update_retention_case(
                conn,
                user,
                case_id,
                body.status,
                body.assigned_to,
                body.priority,
                body.recommended_offer,
                body.note,
            )
            return RetentionCaseOut(**updated)

    # ---------- Pengguna & Audit Log ----------
    @application.get("/api/users/assignees")
    def get_assignees(_: dict = Depends(get_current_user)) -> list[dict]:
        with get_connection(cfg.database_path) as conn:
            rows = conn.execute(
                "SELECT id, username, full_name, role FROM users WHERE is_active = 1 ORDER BY full_name ASC"
            ).fetchall()
            return [dict(r) for r in rows]

    @application.get("/api/users", response_model=list[UserSummary])
    def admin_list_users(_: dict = Depends(require_roles("admin"))) -> list[UserSummary]:
        with get_connection(cfg.database_path) as conn:
            return [
                UserSummary(
                    id=int(r["id"]),
                    username=r["username"],
                    full_name=r["full_name"],
                    role=r["role"],
                    is_active=bool(r["is_active"]),
                    created_at=r["created_at"],
                )
                for r in list_users(conn)
            ]

    @application.post("/api/users", response_model=UserSummary, status_code=201)
    def admin_create_user(
        body: UserCreateRequest,
        actor: dict = Depends(require_roles("admin")),
    ) -> UserSummary:
        with get_connection(cfg.database_path) as conn:
            if get_user_by_username(conn, body.username):
                raise HTTPException(status_code=409, detail="Username sudah terdaftar.")
            now = utc_now()
            cur = conn.execute(
                "INSERT INTO users (username, full_name, role, password_hash, is_active, created_at) VALUES (?, ?, ?, ?, 1, ?)",
                (body.username, body.full_name, body.role, hash_password(body.password), now),
            )
            uid = int(cur.lastrowid)
            log_audit(conn, actor["id"], "USER_CREATED", "user", body.username, {"role": body.role})
            return UserSummary(
                id=uid,
                username=body.username,
                full_name=body.full_name,
                role=body.role,
                is_active=True,
                created_at=now,
            )

    @application.patch("/api/users/{user_id}/status", response_model=UserSummary)
    def admin_toggle_user(
        user_id: int,
        body: UserStatusUpdate,
        actor: dict = Depends(require_roles("admin")),
    ) -> UserSummary:
        if user_id == actor["id"] and not body.is_active:
            raise HTTPException(status_code=409, detail="Administrator tidak dapat menonaktifkan akunnya sendiri.")
        with get_connection(cfg.database_path) as conn:
            target = get_user_by_id(conn, user_id)
            if not target:
                raise HTTPException(status_code=404, detail="Pengguna tidak ditemukan.")
            conn.execute("UPDATE users SET is_active = ? WHERE id = ?", (1 if body.is_active else 0, user_id))
            log_audit(
                conn,
                actor["id"],
                "USER_STATUS_UPDATED",
                "user",
                target["username"],
                {"is_active": body.is_active},
            )
            updated = get_user_by_id(conn, user_id)
            return UserSummary(
                id=int(updated["id"]),
                username=updated["username"],
                full_name=updated["full_name"],
                role=updated["role"],
                is_active=bool(updated["is_active"]),
                created_at=updated["created_at"],
            )

    @application.get("/api/audit-logs", response_model=list[AuditLogOut])
    def get_audit_logs(
        limit: int = Query(default=100, ge=1, le=300),
        _: dict = Depends(require_roles("admin", "lead")),
    ) -> list[AuditLogOut]:
        with get_connection(cfg.database_path) as conn:
            return [AuditLogOut(**a) for a in list_audit_logs(conn, limit=limit)]

    # ---------- Frontend Static ----------
    @application.get("/")
    def index() -> FileResponse:
        return FileResponse(FRONTEND_DIR / "index.html")

    application.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")
    return application


app = create_app()
