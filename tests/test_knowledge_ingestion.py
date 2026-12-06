import io

import pandas as pd
import pytest

from app.services.knowledge_ingestion import KnowledgeIngestionError, workbook_rows


def workbook_bytes():
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        pd.DataFrame([
            {"Dish": "Chicken Biryani", "Price": 650},
            {"Dish": "Seekh Kebab", "Price": 500},
            {"Dish": None, "Price": None},
        ]).to_excel(writer, sheet_name="Menu", index=False)
        pd.DataFrame([{"Branch": "DHA", "City": "Karachi"}]).to_excel(
            writer, sheet_name="Branches", index=False
        )
    return buffer.getvalue()


def test_workbook_rows_reads_all_sheets_and_skips_empty_rows():
    rows = workbook_rows(workbook_bytes(), "restaurant.xlsx")
    assert len(rows) == 3
    assert rows[0]["sheet"] == "Menu"
    assert "Chicken Biryani" in rows[0]["text"]
    assert rows[-1]["sheet"] == "Branches"


def test_workbook_rejects_non_xlsx():
    with pytest.raises(KnowledgeIngestionError, match="\.xlsx"):
        workbook_rows(b"not excel", "restaurant.csv")


def test_workbook_rejects_empty_workbook():
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        pd.DataFrame(columns=["Dish", "Price"]).to_excel(writer, index=False)
    with pytest.raises(KnowledgeIngestionError, match="No non-empty rows"):
        workbook_rows(buffer.getvalue(), "empty.xlsx")
