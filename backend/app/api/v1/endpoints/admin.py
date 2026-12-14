from fastapi import APIRouter

from app.api.deps import AuthDep
from app.core.errors import ApiError

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/experiments")
def list_experiments(context: AuthDep) -> dict:
    if context.user.role != "admin":
        raise ApiError(403, "FORBIDDEN", "Accès réservé aux administrateurs.")
    return {"items": [], "page": 1, "limit": 20, "total": 0}
