from conftest import register


def test_student_journey_persists_after_relogin(client):
    headers = register(client, "journey@example.com", "intermediate")

    profile = client.put(
        "/api/profile",
        headers=headers,
        json={
            "city": "Hyderabad",
            "school_name": "Test Junior College",
            "interests": "software engineering and data analysis",
        },
    )
    assert profile.status_code == 200
    assert profile.json()["city"] == "Hyderabad"

    overview = client.get("/api/level/overview", headers=headers)
    assert overview.status_code == 200
    assert overview.json()["education_level"] == "intermediate"
    assert overview.json()["pathways"]

    search = client.get("/api/research/search?q=engineering&kind=courses", headers=headers)
    assert search.status_code == 200
    assert search.json()["results"]["courses"]

    goal = client.post(
        "/api/goals",
        headers=headers,
        json={"title": "Compare engineering course options", "notes": "Explore software projects"},
    )
    assert goal.status_code == 201
    goal_id = goal.json()["id"]

    questions = client.get("/api/identify/questions", headers=headers).json()["questions"]
    answers = [
        {"question_id": question["id"], "option_id": question["options"][0]["id"]}
        for question in questions
    ]
    saved_result = client.post("/api/identify/submit", headers=headers, json={"answers": answers})
    assert saved_result.status_code == 200
    assert saved_result.json()["pathways"]
    assert saved_result.json()["courses"]
    assert saved_result.json()["colleges"]
    assert saved_result.json()["next_steps"]
    assert any("profile" in course["why_recommended"] for course in saved_result.json()["courses"])
    assert any("active goals" in course["why_recommended"] for course in saved_result.json()["courses"])

    skills = client.get("/api/skills", headers=headers).json()["items"]
    skill = skills[0]
    progress = client.put(
        f"/api/progress/{skill['id']}",
        headers=headers,
        json={"status": "completed"},
    )
    assert progress.status_code == 200

    dashboard = client.get("/api/dashboard", headers=headers).json()
    assert dashboard["has_identify"] is True
    assert dashboard["goals_count"] == 1
    assert dashboard["active_goals"] == 1
    assert dashboard["goal_preview"][0]["id"] == goal_id
    assert dashboard["latest_recommendations"]["pathways"]
    assert dashboard["progress"]["completed_skills"] == 1

    assert client.put(
        f"/api/goals/{goal_id}", headers=headers, json={"status": "completed"}
    ).status_code == 200
    assert client.get("/api/dashboard", headers=headers).json()["active_goals"] == 0

    assert client.post("/api/auth/logout", headers=headers).status_code == 200
    login = client.post(
        "/api/auth/login",
        json={"email": "journey@example.com", "password": "long-test-password"},
    )
    assert login.status_code == 200
    relogin_headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    assert client.get("/api/profile", headers=relogin_headers).json()["city"] == "Hyderabad"
    assert len(client.get("/api/goals", headers=relogin_headers).json()["items"]) == 1
    assert client.get("/api/identify/latest", headers=relogin_headers).json()["session"] is not None
    persisted_progress = client.get("/api/progress", headers=relogin_headers).json()["items"]
    assert next(item for item in persisted_progress if item["skill_id"] == skill["id"])["status"] == "completed"


def test_static_pages_and_shared_assets_are_served(client):
    pages = [
        ("/", "RISE"),
        ("/login.html", "login-form"),
        ("/register.html", "register-form"),
        ("/dashboard.html", "dashboard-root"),
        ("/profile.html", "profile-form"),
        ("/guidance.html", "guidance-root"),
        ("/research.html", "research-form"),
        ("/identify.html", "identify-form"),
        ("/skill.html", "skill-root"),
        ("/evolve.html", "goal-form"),
    ]
    for path, marker in pages:
        response = client.get(path)
        assert response.status_code == 200
        assert marker in response.text

    for path in (
        "/styles.css",
        "/js/config.js",
        "/js/api.js",
        "/js/auth.js",
        "/js/layout.js",
        "/js/pages/dashboard.js",
        "/js/pages/guidance.js",
        "/js/pages/research.js",
        "/js/pages/identify.js",
        "/js/pages/skill.js",
        "/js/pages/evolve.js",
        "/js/pages/profile.js",
        "/js/pages/register.js",
        "/js/pages/login.js",
    ):
        assert client.get(path).status_code == 200
