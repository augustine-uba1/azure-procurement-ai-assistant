from pathlib import Path as FilePath
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException, Path
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field


class SupplierRisk(BaseModel):
    supplier_id: int
    supplier_name: str
    risk_score: int = Field(ge=0, le=100)
    risk_tier: Literal["low", "high"]


class NotFound(BaseModel):
    detail: str = "Supplier not found"


suppliers = {
    884: SupplierRisk(
        supplier_id=884, supplier_name="Northbridge Software", risk_score=28, risk_tier="low"
    ),
    912: SupplierRisk(
        supplier_id=912, supplier_name="Westfield Systems", risk_score=82, risk_tier="high"
    ),
}

app = FastAPI(title="Supplier Risk API", description="Read-only fictional supplier risk data.")


@app.get("/", include_in_schema=False)
def lookup_page() -> FileResponse:
    return FileResponse(FilePath(__file__).parent / "static" / "index.html")


@app.get(
    "/suppliers/{supplier_id}/risk-score",
    response_model=SupplierRisk,
    operation_id="get_supplier_risk_score",
    summary="Look up a supplier's risk score",
    description="Return the fictional supplier's name, risk tier and score.",
    responses={404: {"model": NotFound, "description": "Supplier not found"}},
)
def get_supplier_risk_score(
    supplier_id: Annotated[int, Path(gt=0, description="A positive supplier ID")],
) -> SupplierRisk:
    supplier = suppliers.get(supplier_id)
    if supplier is None:
        raise HTTPException(status_code=404, detail="Supplier not found")
    return supplier
