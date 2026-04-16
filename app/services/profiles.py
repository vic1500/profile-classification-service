from sqlalchemy import func, select
from sqlalchemy.orm import Session
from uuid6 import uuid7

from app.models.profile import Profile
from app.services.classifier import ExternalClassifier


class ProfilesService:
    def __init__(self, db: Session, classifier: ExternalClassifier) -> None:
        self.db = db
        self.classifier = classifier

    async def create_profile(self, name: str) -> tuple[Profile, bool]:
        normalized_name = name.strip().lower()
        existing = self.db.scalar(
            select(Profile).where(Profile.name_normalized == normalized_name)
        )
        if existing is not None:
            return existing, True

        classification = await self.classifier.classify_name(normalized_name)

        profile = Profile(
            id=str(uuid7()),
            name=normalized_name,
            name_normalized=normalized_name,
            gender=classification.gender,
            gender_probability=classification.gender_probability,
            sample_size=classification.sample_size,
            age=classification.age,
            age_group=classification.age_group,
            country_id=classification.country_id,
            country_probability=classification.country_probability,
        )
        self.db.add(profile)
        self.db.commit()
        self.db.refresh(profile)
        return profile, False

    def get_profile(self, profile_id: str) -> Profile | None:
        return self.db.scalar(select(Profile).where(Profile.id == profile_id))

    def list_profiles(
        self,
        gender: str | None = None,
        country_id: str | None = None,
        age_group: str | None = None,
    ) -> list[Profile]:
        query = select(Profile)

        if gender:
            query = query.where(func.lower(Profile.gender) == gender.lower())
        if country_id:
            query = query.where(func.lower(Profile.country_id) == country_id.lower())
        if age_group:
            query = query.where(func.lower(Profile.age_group) == age_group.lower())

        query = query.order_by(Profile.created_at.desc())
        return list(self.db.scalars(query).all())

    def delete_profile(self, profile_id: str) -> bool:
        profile = self.get_profile(profile_id)
        if profile is None:
            return False

        self.db.delete(profile)
        self.db.commit()
        return True
