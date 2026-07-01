from fastapi import APIRouter
from pydantic import BaseModel

from app.memory import create_patient, get_patient_history

router = APIRouter()


class CreatePatientRequest(BaseModel):
    display_name: str
    region: str | None = None


class CreatePatientResponse(BaseModel):
    patient_id: str


@router.post("/patients", response_model=CreatePatientResponse)
def create_patient_route(req: CreatePatientRequest):
    patient_id = create_patient(req.display_name, req.region)
    return CreatePatientResponse(patient_id=patient_id)


@router.get("/patients/{patient_id}/history")
def get_history_route(patient_id: str):
    return {"patient_id": patient_id, "history": get_patient_history("api-direct", patient_id)}
