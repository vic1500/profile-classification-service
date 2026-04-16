import asyncio
from dataclasses import dataclass

import httpx

from app.core.exceptions import UpstreamAPIError


@dataclass(frozen=True)
class ClassificationPayload:
    gender: str
    gender_probability: float
    sample_size: int
    age: int
    age_group: str
    country_id: str
    country_probability: float


class ExternalClassifier:
    async def classify_name(self, name: str) -> ClassificationPayload:
        async with httpx.AsyncClient(timeout=10.0) as client:
            genderize_task = self._fetch_json(client, f"https://api.genderize.io?name={name}", "Genderize")
            agify_task = self._fetch_json(client, f"https://api.agify.io?name={name}", "Agify")
            nationalize_task = self._fetch_json(client, f"https://api.nationalize.io?name={name}", "Nationalize")
            genderize_data, agify_data, nationalize_data = await asyncio.gather(
                genderize_task,
                agify_task,
                nationalize_task,
            )

        gender = genderize_data.get("gender")
        sample_size = genderize_data.get("count")
        gender_probability = genderize_data.get("probability")
        if gender is None or sample_size in (None, 0) or gender_probability is None:
            raise UpstreamAPIError("Genderize")

        age = agify_data.get("age")
        if age is None:
            raise UpstreamAPIError("Agify")

        countries = nationalize_data.get("country") or []
        if not countries:
            raise UpstreamAPIError("Nationalize")

        top_country = max(countries, key=lambda item: item.get("probability") or 0)
        country_id = top_country.get("country_id")
        country_probability = top_country.get("probability")
        if country_id is None or country_probability is None:
            raise UpstreamAPIError("Nationalize")

        return ClassificationPayload(
            gender=str(gender).lower(),
            gender_probability=float(gender_probability),
            sample_size=int(sample_size),
            age=int(age),
            age_group=self._get_age_group(int(age)),
            country_id=str(country_id).upper(),
            country_probability=float(country_probability),
        )

    @staticmethod
    async def _fetch_json(client: httpx.AsyncClient, url: str, external_api: str) -> dict:
        try:
            response = await client.get(url)
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise UpstreamAPIError(external_api) from exc

        data = response.json()
        if not isinstance(data, dict):
            raise UpstreamAPIError(external_api)
        return data

    @staticmethod
    def _get_age_group(age: int) -> str:
        if age <= 12:
            return "child"
        if age <= 19:
            return "teenager"
        if age <= 59:
            return "adult"
        return "senior"


_classifier_instance = ExternalClassifier()


def get_classifier() -> ExternalClassifier:
    return _classifier_instance
