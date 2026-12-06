"""Excel-to-MongoDB knowledge ingestion with Gemini embeddings."""
from __future__ import annotations

import hashlib
import io
from datetime import datetime, timezone
from typing import Any

import pandas as pd
from google import genai
from google.genai import types
from pymongo.collection import Collection

MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_ROWS = 5000
BATCH_SIZE = 16


class KnowledgeIngestionError(ValueError):
    """Raised when an Excel workbook cannot be safely ingested."""


def _cell_text(value: Any) -> str:
    if value is None:
        return ""
    try:
        if pd.isna(value):
            return ""
    except (TypeError, ValueError):
        pass
    if isinstance(value, (datetime, pd.Timestamp)):
        return value.isoformat()
    return str(value).strip()


def workbook_rows(data: bytes, filename: str) -> list[dict[str, Any]]:
    if len(data) > MAX_UPLOAD_BYTES:
        raise KnowledgeIngestionError("Workbook exceeds the 10 MB upload limit.")
    if not filename.lower().endswith(".xlsx"):
        raise KnowledgeIngestionError("Please upload an .xlsx Excel workbook.")
    try:
        sheets = pd.read_excel(io.BytesIO(data), sheet_name=None, engine="openpyxl")
    except Exception as exc:
        raise KnowledgeIngestionError("Could not read this Excel workbook. Check that it is a valid .xlsx file.") from exc

    rows: list[dict[str, Any]] = []
    for sheet_name, frame in sheets.items():
        frame = frame.dropna(how="all")
        for row_number, record in enumerate(frame.to_dict(orient="records"), start=2):
            fields = {str(key).strip(): _cell_text(value) for key, value in record.items()
                      if str(key).strip() and _cell_text(value)}
            if not fields:
                continue
            text = "\n".join(f"{key}: {value}" for key, value in fields.items())
            rows.append({"sheet": str(sheet_name), "row_number": row_number,
                         "fields": fields, "text": f"Sheet: {sheet_name}\n{text}"})
            if len(rows) > MAX_ROWS:
                raise KnowledgeIngestionError(f"Workbook exceeds the {MAX_ROWS:,} non-empty row limit.")
    if not rows:
        raise KnowledgeIngestionError("No non-empty rows were found in this workbook.")
    return rows


def ingest_workbook(data: bytes, filename: str, collection: Collection,
                    api_key: str, model: str = "gemini-embedding-001") -> dict[str, Any]:
    if not api_key:
        raise KnowledgeIngestionError("Gemini API key is not configured on the backend.")
    rows = workbook_rows(data, filename)
    source_hash = hashlib.sha256(data).hexdigest()
    client = genai.Client(api_key=api_key)
    now = datetime.now(timezone.utc)
    inserted = 0
    updated = 0

    for start in range(0, len(rows), BATCH_SIZE):
        batch = rows[start:start + BATCH_SIZE]
        response = client.models.embed_content(
            model=model,
            contents=[row["text"] for row in batch],
            config=types.EmbedContentConfig(task_type="RETRIEVAL_DOCUMENT"),
        )
        vectors = response.embeddings or []
        if len(vectors) != len(batch):
            raise KnowledgeIngestionError("Gemini returned an unexpected number of embeddings.")
        operations = []
        for row, vector in zip(batch, vectors):
            values = vector.values or []
            if not values:
                raise KnowledgeIngestionError("Gemini returned an empty embedding.")
            chunk_id = hashlib.sha256(
                f"{source_hash}:{row['sheet']}:{row['row_number']}".encode("utf-8")
            ).hexdigest()
            document = {
                "_id": chunk_id,
                "source_id": source_hash,
                "source_name": filename,
                "sheet": row["sheet"],
                "row_number": row["row_number"],
                "content": row["text"],
                "fields": row["fields"],
                "embedding": [float(value) for value in values],
                "embedding_model": model,
                "embedding_dimensions": len(values),
                "updated_at": now,
            }
            existing = collection.find_one({"_id": chunk_id}, {"_id": 1})
            if existing:
                updated += 1
            else:
                inserted += 1
            operations.append(document)
        if operations:
            from pymongo import ReplaceOne
            collection.bulk_write(
                [ReplaceOne({"_id": doc["_id"]}, doc, upsert=True) for doc in operations],
                ordered=False,
            )

    return {
        "source_name": filename,
        "source_id": source_hash,
        "rows_processed": len(rows),
        "inserted": inserted,
        "updated": updated,
        "embedding_model": model,
        "embedding_dimensions": len(rows) and len(vectors[0].values or []),
        "collection": collection.name,
    }
