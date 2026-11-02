from flask import Blueprint, jsonify

from app.services.project_service import (
    get_all_projects,
    get_all_comparisons,
)

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.get("/dashboard/summary")
def get_dashboard_summary():
    """Return summary statistics for the dashboard."""

    try:
        projects = get_all_projects()
        comparisons = get_all_comparisons()

        total_projects = len(projects)

        api_changes_detected = sum(
            comparison.get("total_changes", 0)
            for comparison in comparisons
        )

        breaking_changes = sum(
            comparison.get("breaking_changes", 0)
            for comparison in comparisons
        )

        recent_activity = sorted(
            comparisons,
            key=lambda comparison: comparison.get("created_at", ""),
            reverse=True,
        )[:5]

        return jsonify({
            "success": True,
            "total_projects": total_projects,
            "api_changes_detected": api_changes_detected,
            "breaking_changes": breaking_changes,
            "critical_issues": None,
            "recent_activity": recent_activity,
        }), 200

    except (OSError, RuntimeError):
        return jsonify({
            "success": False,
            "message": "Unable to load dashboard summary.",
        }), 500
