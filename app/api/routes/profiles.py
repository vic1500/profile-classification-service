from datetime import timezone
from typing import Any

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import AppError
from app.models.profile import Profile
from app.services.classifier import ExternalClassifier, get_classifier
from app.services.profiles import ProfilesService

router = APIRouter(prefix="/api/profiles", tags=["profiles"])


def get_profiles_service(
    db: Session = Depends(get_db),
    classifier: ExternalClassifier = Depends(get_classifier),
) -> ProfilesService:
    return ProfilesService(db=db, classifier=classifier)


def _format_utc_iso8601(value) -> str:
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _to_detail_payload(profile: Profile) -> dict[str, Any]:
    return {
        "id": profile.id,
        "name": profile.name,
        "gender": profile.gender,
        "gender_probability": profile.gender_probability,
        "sample_size": profile.sample_size,
        "age": profile.age,
        "age_group": profile.age_group,
        "country_id": profile.country_id,
        "country_probability": profile.country_probability,
        "created_at": _format_utc_iso8601(profile.created_at),
    }


def _to_list_payload(profile: Profile) -> dict[str, Any]:
    return {
        "id": profile.id,
        "name": profile.name,
        "gender": profile.gender,
        "age": profile.age,
        "age_group": profile.age_group,
        "country_id": profile.country_id,
    }


def _extract_name(payload: dict[str, Any]) -> str:
    if "name" not in payload:
        raise AppError(status_code=400, message="Missing or empty name")

    name = payload["name"]
    if not isinstance(name, str):
        raise AppError(status_code=422, message="Invalid type")

    normalized = name.strip().lower()
    if not normalized:
        raise AppError(status_code=400, message="Missing or empty name")

    return normalized


@router.post("", status_code=201)
async def create_profile(
    payload: dict[str, Any],
    response: Response,
    service: ProfilesService = Depends(get_profiles_service),
) -> dict[str, Any]:
    name = _extract_name(payload)

    profile, already_exists = await service.create_profile(name)
    if already_exists:
        response.status_code = 200
        return {
            "status": "success",
            "message": "Profile already exists",
            "data": _to_detail_payload(profile),
        }

    return {
        "status": "success",
        "data": _to_detail_payload(profile),
    }


@router.get("/{profile_id}")
def get_profile(
    profile_id: str,
    service: ProfilesService = Depends(get_profiles_service),
) -> dict[str, Any]:
    profile = service.get_profile(profile_id)
    if profile is None:
        raise AppError(status_code=404, message="Profile not found")

    return {
        "status": "success",
        "data": _to_detail_payload(profile),
    }


@router.get("")
def list_profiles(
    gender: str | None = Query(default=None),
    country_id: str | None = Query(default=None),
    age_group: str | None = Query(default=None),
    service: ProfilesService = Depends(get_profiles_service),
) -> dict[str, Any]:
    profiles = service.list_profiles(gender=gender, country_id=country_id, age_group=age_group)
    data = [_to_list_payload(profile) for profile in profiles]

    return {
        "status": "success",
        "count": len(data),
        "data": data,
    }


@router.delete("/{profile_id}", status_code=204)
def delete_profile(
    profile_id: str,
    service: ProfilesService = Depends(get_profiles_service),
) -> Response:
    deleted = service.delete_profile(profile_id)
    if not deleted:
        raise AppError(status_code=404, message="Profile not found")

    return Response(status_code=204)
