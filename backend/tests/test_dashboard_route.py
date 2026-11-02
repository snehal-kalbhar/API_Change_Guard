import pytest

from app import create_app


@pytest.fixture
def client():
    app = create_app()
    app.config["TESTING"] = True
    return app.test_client()


def test_dashboard_summary_empty(client, monkeypatch):
    monkeypatch.setattr(
        "app.routes.dashboard.get_all_projects",
        lambda: [],
    )
    monkeypatch.setattr(
        "app.routes.dashboard.get_all_comparisons",
        lambda: [],
    )

    response = client.get("/api/dashboard/summary")

    assert response.status_code == 200
    assert response.get_json() == {
        "success": True,
        "total_projects": 0,
        "api_changes_detected": 0,
        "breaking_changes": 0,
        "critical_issues": None,
        "recent_activity": [],
    }


def test_dashboard_summary_aggregates_data(client, monkeypatch):
    monkeypatch.setattr(
        "app.routes.dashboard.get_all_projects",
        lambda: [{"id": "1"}, {"id": "2"}],
    )
    monkeypatch.setattr(
        "app.routes.dashboard.get_all_comparisons",
        lambda: [
            {
                "total_changes": 5,
                "breaking_changes": 2,
                "created_at": "2026-11-01T10:00:00",
            },
            {
                "total_changes": 3,
                "breaking_changes": 1,
                "created_at": "2026-11-02T10:00:00",
            },
        ],
    )

    response = client.get("/api/dashboard/summary")
    data = response.get_json()

    assert response.status_code == 200
    assert data["total_projects"] == 2
    assert data["api_changes_detected"] == 8
    assert data["breaking_changes"] == 3
    assert data["critical_issues"] is None
    assert len(data["recent_activity"]) == 2


def test_dashboard_summary_returns_latest_five(client, monkeypatch):
    comparisons = [
        {
            "total_changes": 1,
            "breaking_changes": 0,
            "created_at": f"2026-11-{day:02d}T10:00:00",
        }
        for day in range(1, 8)
    ]

    monkeypatch.setattr(
        "app.routes.dashboard.get_all_projects",
        lambda: [],
    )
    monkeypatch.setattr(
        "app.routes.dashboard.get_all_comparisons",
        lambda: comparisons,
    )

    response = client.get("/api/dashboard/summary")
    recent = response.get_json()["recent_activity"]

    assert response.status_code == 200
    assert len(recent) == 5
    assert recent[0]["created_at"] == "2026-11-07T10:00:00"
    assert recent[-1]["created_at"] == "2026-11-03T10:00:00"


def test_dashboard_summary_handles_storage_error(client, monkeypatch):
    def raise_error():
        raise OSError("Storage unavailable")

    monkeypatch.setattr(
        "app.routes.dashboard.get_all_projects",
        raise_error,
    )

    response = client.get("/api/dashboard/summary")

    assert response.status_code == 500
    assert response.get_json() == {
        "success": False,
        "message": "Unable to load dashboard summary.",
    }