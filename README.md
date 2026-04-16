# Name Classification API (Stage 1)

FastAPI service that:
- accepts a name
- calls Genderize, Agify, and Nationalize
- applies classification logic
- stores results in a database
- exposes endpoints for create/read/list/delete

## Project Structure

app/
- api/routes/profiles.py: endpoint handlers and response mapping
- core/database.py: SQLAlchemy engine/session setup
- core/exceptions.py: structured API errors
- models/profile.py: database model
- services/classifier.py: external API integration + classification
- services/profiles.py: business logic and persistence
- main.py: FastAPI app setup, CORS, exception handlers

tests/
- conftest.py: test app + dependency overrides
- test_profiles.py: endpoint behavior tests

## Requirements

- Python 3.12+

Install dependencies:

```bash
pip install -r requirements.txt
```

## Run Locally

```bash
uvicorn app.main:app --reload
```

API base: `http://127.0.0.1:8000`

## Endpoints

- `POST /api/profiles`
- `GET /api/profiles/{id}`
- `GET /api/profiles`
- `DELETE /api/profiles/{id}`

## Notes

- CORS allows all origins (`*`).
- IDs are generated as UUID v7.
- Timestamps are returned in UTC ISO 8601 format.
- Name creation is idempotent (same name returns existing profile).
- Filters on `gender`, `country_id`, and `age_group` are case-insensitive.

## Run Tests

```bash
pytest -q
```
