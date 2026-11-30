import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.db import SessionLocal, migrate_schema
from app.domain.consent import ConsentRequired, EnrollmentError, NotGuardian
from app.domain.graph import GraphError
from app.domain.weights import WeightError
from app.errors import NotFound, UsageLimitReached

log = logging.getLogger("app")


@asynccontextmanager
async def lifespan(_: FastAPI):
    migrate_schema()
    if get_settings().auto_seed:
        from app.seed.run import is_seeded, seed_all

        with SessionLocal() as db:
            if not is_seeded(db):
                log.warning("Banco vazio: carregando seed sintético (pode levar alguns segundos)...")
                log.warning("Seed: %s", seed_all(db))
            else:
                from app.seed.loader import sync_questions

                added = sync_questions(db)
                if added:
                    log.warning("Banco de questões atualizado: %d questões curadas novas.", added)
    yield


app = FastAPI(
    title="App de Estudo Adaptativo BNCC (PoC)",
    version="1.0.0",
    description="PoC: grafo BNCC, BKT, diagnóstico e relatórios. LLM isolado atrás de interfaces.",
    lifespan=lifespan,
)


def _error(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"detail": {"code": code, "message": message}})


@app.exception_handler(ConsentRequired)
async def _consent(_: Request, exc: ConsentRequired):
    return _error(403, exc.code, "O responsável ainda não deu o consentimento para o uso dos dados desta criança.")


@app.exception_handler(NotGuardian)
async def _not_guardian(_: Request, exc: NotGuardian):
    return _error(403, exc.code, str(exc))


@app.exception_handler(PermissionError)
async def _forbidden(_: Request, exc: PermissionError):
    return _error(403, "sem_acesso", str(exc))


@app.exception_handler(EnrollmentError)
async def _enrollment(_: Request, exc: EnrollmentError):
    return _error(409, exc.code, str(exc))


@app.exception_handler(NotFound)
async def _not_found(_: Request, exc: NotFound):
    return _error(404, "nao_encontrado", str(exc))


@app.exception_handler(UsageLimitReached)
async def _limit(_: Request, exc: UsageLimitReached):
    return _error(423, exc.code, str(exc))


@app.exception_handler(GraphError)
@app.exception_handler(WeightError)
async def _invalid(_: Request, exc: ValueError):
    return _error(422, "regra_invalida", str(exc))


@app.get("/api/health", tags=["infra"])
def health() -> dict:
    settings = get_settings()
    return {"status": "ok", "llm_provider": settings.llm_provider,
            "whatsapp": {"configured": settings.whatsapp_configured}}


from app.api import (  # noqa: E402
    admin, auth, graph, guardian, homework, metrics, minigames, reports, review, students, study, teacher, whatsapp,
)

for router in (auth.router, graph.router, students.router, study.router, minigames.router, homework.router,
               guardian.router, admin.router, teacher.router, review.router, metrics.router, reports.router):
    app.include_router(router)
app.include_router(whatsapp.router)
