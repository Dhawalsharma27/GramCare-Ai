from typing import Optional, List, Dict, Any
from fastapi import APIRouter, HTTPException, Query

from backend.db import (
    list_patients_scoped,
    get_patient_by_id,
    get_patient_consultations,
    get_token_by_id,
    get_family_members,
    get_family_member_by_id
)

router = APIRouter(prefix="/api/patients", tags=["Patients"])

@router.get("")
def get_all_patients(
    search: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    role: Optional[str] = Query(None, description="Role context: patient, asha, admin"),
    user_id: Optional[str] = Query(None, description="User ID for patient privacy isolation"),
    family_member_id: Optional[str] = Query(None, description="Selected family member ID or 'SELF'"),
    token_id: Optional[str] = Query(None, description="Scoped patient token ID for ASHA workers"),
    asha_worker_id: Optional[str] = Query(None, description="ASHA worker ID")
):
    """
    Retrieve list of patients strictly scoped to caller's privacy boundaries:
    - User/Patient: Only Self or chosen family member's isolated records.
    - ASHA Worker: Only records according to verified Token Number (strict token data isolation).
    - Admin: Universal access to all records in the system.
    """
    return list_patients_scoped(
        role=role,
        user_id=user_id,
        family_member_id=family_member_id,
        token_id=token_id,
        asha_worker_id=asha_worker_id,
        search=search,
        limit=limit
    )

@router.get("/{patient_id}")
def get_patient_details(patient_id: str):
    """Get single patient profile details across patients, tokens, or family members."""
    patient = get_patient_by_id(patient_id)
    if not patient:
        # Check if it is a token ID
        token = get_token_by_id(patient_id)
        if token:
            return {
                "patient_id": token["token_id"],
                "name": token["patient_name"],
                "phone": token["phone"],
                "village": token["village"],
                "age": token["age"],
                "gender": token["gender"],
                "is_pregnant": 0,
                "comorbidities": [],
                "allergies": [],
                "created_at": token["created_at"]
            }
        # Check if it is a family member ID
        family_member = get_family_member_by_id(patient_id)
        if family_member:
            return {
                "patient_id": family_member["member_id"],
                "name": family_member["name"],
                "relation": family_member.get("relation"),
                "phone": None,
                "village": "Family Vault",
                "age": family_member.get("age"),
                "gender": family_member.get("gender"),
                "is_pregnant": family_member.get("is_pregnant", False),
                "comorbidities": family_member.get("comorbidities", []),
                "allergies": family_member.get("allergies", []),
                "created_at": family_member.get("created_at")
            }
        raise HTTPException(status_code=404, detail="Patient profile not found.")
    return patient

@router.get("/{patient_id}/timeline")
def get_patient_timeline(
    patient_id: str,
    role: Optional[str] = Query(None, description="Caller role: patient, asha, admin"),
    user_id: Optional[str] = Query(None, description="User ID for patient privacy"),
    family_member_id: Optional[str] = Query(None, description="Family member ID or 'SELF'"),
    token_id: Optional[str] = Query(None, description="ASHA Token ID")
):
    """
    Returns full longitudinal history of consultations for this patient,
    token, or family member, strictly enforcing privacy boundaries.
    """
    patient = get_patient_by_id(patient_id)
    if not patient:
        token = get_token_by_id(patient_id)
        if token:
            patient = {
                "patient_id": token["token_id"],
                "name": token["patient_name"],
                "phone": token["phone"],
                "village": token["village"],
                "age": token["age"],
                "gender": token["gender"]
            }
        else:
            family_member = get_family_member_by_id(patient_id)
            if family_member:
                patient = {
                    "patient_id": family_member["member_id"],
                    "name": family_member["name"],
                    "relation": family_member.get("relation"),
                    "phone": None,
                    "village": "Family Vault",
                    "age": family_member.get("age"),
                    "gender": family_member.get("gender")
                }
            else:
                patient = {"patient_id": patient_id, "name": "Patient Record"}

    consultations = get_patient_consultations(
        patient_id=patient_id,
        user_id=user_id,
        family_member_id=family_member_id,
        token_id=token_id,
        role=role,
        limit=25
    )
    return {
        "patient": patient,
        "total_consultations": len(consultations),
        "timeline": consultations
    }

