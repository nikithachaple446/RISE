from datetime import datetime, timedelta, timezone

import jwt

from backend.app.config import Settings, get_settings
from backend.app.models import Resource, Skill
from backend.app.security import create_access_token, hash_password, verify_password
from backend.app.seed import seed_if_empty
from conftest import SessionLocal, register
from backend.app.database import engine


def test_password_hashing_and_login(client):
    password = "long-test-password"
    password_hash = hash_password(password)
    assert password_hash != password
    assert verify_password(password, password_hash)
    assert not verify_password("wrong-password", password_hash)
    assert not verify_password("x" * 80, password_hash)

    headers = register(client, "first@example.com")
    assert client.get("/api/auth/me", headers=headers).status_code == 200
    login = client.post("/api/auth/login", json={"email": "first@example.com", "password": password})
    assert login.status_code == 200
    assert login.json()["token_type"] == "bearer"
    assert client.post(
        "/api/auth/login", json={"email": "first@example.com", "password": "incorrect"}
    ).status_code == 401


def test_registration_validation_duplicate_and_safe_errors(client):
    register(client, "duplicate@example.com")
    duplicate = client.post(
        "/api/auth/register",
        json={
            "full_name": "Test Student",
            "email": "duplicate@example.com",
            "password": "long-test-password",
            "confirm_password": "long-test-password",
            "education_level": "ssc",
        },
    )
    assert duplicate.status_code == 409

    invalid = client.post(
        "/api/auth/register",
        json={
            "full_name": "Test Student",
            "email": "bad-email",
            "password": "sensitive-invalid-password",
            "confirm_password": "different-invalid-password",
            "education_level": "unknown",
        },
    )
    assert invalid.status_code == 422
    assert "sensitive-invalid-password" not in invalid.text
    assert "different-invalid-password" not in invalid.text


def test_jwt_validation_and_protected_routes(client):
    assert client.get("/api/profile").status_code == 401
    assert client.get("/api/goals").status_code == 401
    assert client.get("/api/identify/questions").status_code == 401

    bad_subject = create_access_token("not-an-integer")
    response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {bad_subject}"})
    assert response.status_code == 401

    headers = register(client, "tamper@example.com")
    token = headers["Authorization"].split(" ", 1)[1]
    altered = token[:-1] + ("a" if token[-1] != "a" else "b")
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {altered}"}).status_code == 401

    expired = jwt.encode(
        {"sub": "1", "exp": datetime.now(timezone.utc) - timedelta(seconds=1)},
        get_settings().secret_key,
        algorithm=get_settings().algorithm,
    )
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {expired}"}).status_code == 401


def test_production_settings_require_a_strong_secret():
    production_options = {
        "app_env": "production",
        "cors_origins": "https://rise.example.com",
        "_env_file": None,
    }
    try:
        Settings(secret_key="development-only-not-for-production", **production_options)
    except ValueError:
        pass
    else:
        raise AssertionError("Production accepted the development signing key.")

    try:
        Settings(secret_key="replace-with-a-long-random-string", **production_options)
    except ValueError:
        pass
    else:
        raise AssertionError("Production accepted the example signing key.")

    try:
        Settings(secret_key="a" * 40, **production_options)
    except ValueError:
        pass
    else:
        raise AssertionError("Production accepted a low-diversity signing key.")

    Settings(
        secret_key="A9f1xQ7vK3pL8mR2wZ5cD0hN6sB4tY1u",
        **production_options,
    )

    try:
        Settings(
            secret_key="A9f1xQ7vK3pL8mR2wZ5cD0hN6sB4tY1u",
            app_env="production",
            cors_origins="http://rise.example.com",
            _env_file=None,
        )
    except ValueError:
        pass
    else:
        raise AssertionError("Production accepted an insecure HTTP CORS origin.")


def test_profile_goals_and_identify_data_are_user_scoped(client):
    first = register(client, "owner@example.com", "intermediate")
    second = register(client, "other@example.com", "ssc")

    updated = client.put(
        "/api/profile",
        headers=first,
        json={
            "full_name": "Owner Student",
            "city": "Hyderabad",
            "education_level": "degree",
            "interests": "Interested in software engineering",
        },
    )
    assert updated.status_code == 200
    assert updated.json()["user"]["education_level"] == "degree"
    assert client.get("/api/profile", headers=second).json()["city"] is None

    goal = client.post(
        "/api/goals",
        headers=first,
        json={"title": "Build a software engineering project", "notes": "Monthly goal"},
    )
    assert goal.status_code == 201
    goal_id = goal.json()["id"]
    assert client.get("/api/goals", headers=second).json()["items"] == []
    assert client.put(
        f"/api/goals/{goal_id}", headers=second, json={"status": "completed"}
    ).status_code == 404
    assert client.delete(f"/api/goals/{goal_id}", headers=second).status_code == 404
    assert client.delete(f"/api/goals/{goal_id}", headers=first).status_code == 204
    assert client.get("/api/goals", headers=first).json()["items"] == []
    assert client.post(
        "/api/goals",
        headers=first,
        json={"title": "Explore software engineering careers"},
    ).status_code == 201

    questions = client.get("/api/identify/questions", headers=first).json()["questions"]
    answers = [
        {"question_id": question["id"], "option_id": question["options"][0]["id"]}
        for question in questions
    ]
    submitted = client.post("/api/identify/submit", headers=first, json={"answers": answers})
    assert submitted.status_code == 200
    assert submitted.json()["education_level"] == "degree"
    assert submitted.json()["courses"]
    assert all(course["education_level"] == "degree" for course in submitted.json()["courses"])
    assert all(course["why_recommended"] for course in submitted.json()["courses"])
    assert all(skill["roadmap"] for skill in submitted.json()["skills"])
    assert any("profile" in course["why_recommended"] and "active goals" in course["why_recommended"] for course in submitted.json()["courses"])
    assert client.get("/api/identify/latest", headers=first).json()["session"] is not None
    assert client.get("/api/identify/latest", headers=second).json()["session"] is None


def test_questionnaire_rejects_invalid_answers_without_saving(client):
    headers = register(client, "questionnaire@example.com")
    questions = client.get("/api/identify/questions", headers=headers).json()["questions"]
    valid = [
        {"question_id": question["id"], "option_id": question["options"][0]["id"]}
        for question in questions
    ]
    invalid_option = [*valid]
    invalid_option[0] = {"question_id": valid[0]["question_id"], "option_id": "not-real"}
    assert client.post(
        "/api/identify/submit", headers=headers, json={"answers": invalid_option}
    ).status_code == 422

    duplicate_question = [*valid]
    duplicate_question[-1] = dict(valid[0])
    assert client.post(
        "/api/identify/submit", headers=headers, json={"answers": duplicate_question}
    ).status_code == 422
    assert client.post(
        "/api/identify/submit", headers=headers, json={"answers": valid[:-1]}
    ).status_code == 422
    assert client.get("/api/identify/latest", headers=headers).json()["session"] is None


def test_college_and_resource_filters(client):
    headers = register(client, "filters@example.com", "intermediate")
    filtered_colleges = client.get(
        "/api/colleges?q=Hyderabad&city=Hyderabad&college_type=Private",
        headers=headers,
    )
    assert filtered_colleges.status_code == 200
    assert filtered_colleges.json()["items"]
    assert all("Hyderabad" in item["city"] for item in filtered_colleges.json()["items"])
    assert all("Private" in item["college_type"] for item in filtered_colleges.json()["items"])

    no_colleges = client.get("/api/colleges?city=NoSuchCity", headers=headers)
    assert no_colleges.status_code == 200
    assert no_colleges.json()["items"] == []

    no_resources = client.get(
        "/api/resources?category=learning&q=there-is-no-such-resource",
        headers=headers,
    )
    assert no_resources.status_code == 200
    assert no_resources.json()["items"] == []
    assert no_resources.json()["education_level"] == "intermediate"

    resources = client.get(
        "/api/resources?category=admission&education_level=ssc", headers=headers
    ).json()["items"]
    assert all(item["category"] == "admission" for item in resources)
    assert all("ssc" in item["education_levels"] or "other" in item["education_levels"] for item in resources)


def test_skill_progress_is_level_scoped_and_dashboard_consistent(client):
    headers = register(client, "skills@example.com", "ssc")
    available = client.get("/api/progress", headers=headers).json()["items"]
    assert available
    with SessionLocal() as db:
        btech_only = db.query(Skill).filter_by(name="Data structures and algorithms").one()
    rejected = client.put(
        f"/api/progress/{btech_only.id}",
        headers=headers,
        json={"status": "completed"},
    )
    assert rejected.status_code == 404

    target = available[0]
    updated = client.put(
        f"/api/progress/{target['skill_id']}",
        headers=headers,
        json={"status": "in_progress"},
    )
    assert updated.status_code == 200
    tracked = client.get("/api/progress", headers=headers).json()["items"]
    assert next(item for item in tracked if item["skill_id"] == target["skill_id"])["status"] == "in_progress"

    dashboard = client.get("/api/dashboard", headers=headers).json()
    assert dashboard["progress"]["tracked_skills"] == sum(
        item["status"] != "not_started" for item in tracked
    )
    assert 0 <= dashboard["progress"]["percent"] <= 100


def test_catalogue_seed_repairs_missing_rows_without_duplicates(client):
    with SessionLocal() as db:
        initial_count = db.query(Resource).count()
        missing = db.query(Resource).first()
        missing_key = (missing.title, missing.url)
        db.delete(missing)
        db.commit()

        seed_if_empty(db)
        assert db.query(Resource).count() == initial_count
        assert db.query(Resource).filter_by(title=missing_key[0], url=missing_key[1]).count() == 1

        seed_if_empty(db)
        assert db.query(Resource).count() == initial_count


def test_sqlite_foreign_key_enforcement_is_enabled(client):
    with engine.connect() as connection:
        assert connection.exec_driver_sql("PRAGMA foreign_keys").scalar_one() == 1
