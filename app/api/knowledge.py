"""Knowledge-base upload and ingestion endpoints."""
import hmac

from fastapi import APIRouter, File, Header, HTTPException, UploadFile, status

from app.core.config import get_settings
from app.core.database import get_database
from app.services.knowledge_ingestion import KnowledgeIngestionError, ingest_workbook

router = APIRouter(prefix="/knowledge", tags=["Knowledge base"])


@router.post("/excel/upload", status_code=status.HTTP_200_OK)
async def upload_excel_knowledge(
    file: UploadFile = File(...),
    x_admin_token: str | None = Header(default=None),
):
    settings = get_settings()
    if not settings.knowledge_upload_token:
        raise HTTPException(status_code=503, detail="Knowledge upload is disabled until KNOWLEDGE_UPLOAD_TOKEN is configured.")
    if not x_admin_token or not hmac.compare_digest(x_admin_token, settings.knowledge_upload_token):
        raise HTTPException(status_code=401, detail="Invalid admin upload token." )
    if not settings.google_api_key:
        raise HTTPException(status_code=503, detail="Gemini API key is not configured on the backend.")
    data = await file.read()
    try:
        result = ingest_workbook(
            data=data,
            filename=file.filename or "upload.xlsx",
            collection=get_database()["knowledge_chunks"],
            api_key=settings.google_api_key,
            model=settings.google_embedding_model or "gemini-embedding-001",
        )
        return {"status": "completed", **result}
    except KnowledgeIngestionError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Embedding or MongoDB ingestion failed: {type(exc).__name__}") from exc
    finally:
        await file.close()
