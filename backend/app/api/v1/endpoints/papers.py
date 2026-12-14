from fastapi import APIRouter, Request

from app.api.deps import AuthDep, DbDep, SettingsDep
from app.core.security import require_csrf
from app.schemas.papers import FavoriteOut, PaperOut, PaperPage, RatingIn, RatingOut
from app.services.papers import PaperService

router = APIRouter(tags=["papers"])


@router.get("/papers/categories", response_model=list[str])
def list_categories(_context: AuthDep, db: DbDep) -> list[str]:
    return PaperService(db).categories()


@router.get("/papers", response_model=PaperPage)
def list_papers(
    context: AuthDep,
    db: DbDep,
    q: str = "",
    category: str = "",
    page: int = 1,
    limit: int = 20,
    sort: str = "relevance",
) -> PaperPage:
    return PaperService(db).list_papers(
        user_id=context.user.id,
        q=q,
        category=category,
        sort=sort,
        page=page,
        limit=limit,
    )


@router.get("/papers/{paper_id:path}", response_model=PaperOut)
def get_paper(paper_id: str, context: AuthDep, db: DbDep) -> PaperOut:
    return PaperService(db).get_paper(user_id=context.user.id, paper_id=paper_id)


@router.put("/papers/{paper_id:path}/rating", response_model=RatingOut)
def put_rating(
    paper_id: str,
    payload: RatingIn,
    request: Request,
    context: AuthDep,
    db: DbDep,
    settings: SettingsDep,
) -> RatingOut:
    require_csrf(request, settings, context.session.csrf_hash)
    return PaperService(db).rate(
        user_id=context.user.id, paper_id=paper_id, value=payload.value
    )


@router.delete("/papers/{paper_id:path}/rating", response_model=RatingOut)
def delete_rating(
    paper_id: str,
    request: Request,
    context: AuthDep,
    db: DbDep,
    settings: SettingsDep,
) -> RatingOut:
    require_csrf(request, settings, context.session.csrf_hash)
    return PaperService(db).rate(user_id=context.user.id, paper_id=paper_id, value=None)


@router.get("/favorites", response_model=dict)
def list_favorites(context: AuthDep, db: DbDep) -> dict:
    items = PaperService(db).list_favorites(user_id=context.user.id)
    return {"items": items, "page": 1, "limit": 50, "total": len(items)}


@router.put("/favorites/{paper_id:path}", response_model=FavoriteOut)
def add_favorite(
    paper_id: str,
    request: Request,
    context: AuthDep,
    db: DbDep,
    settings: SettingsDep,
) -> FavoriteOut:
    require_csrf(request, settings, context.session.csrf_hash)
    return PaperService(db).add_favorite(user_id=context.user.id, paper_id=paper_id)


@router.delete("/favorites/{paper_id:path}", response_model=FavoriteOut)
def remove_favorite(
    paper_id: str,
    request: Request,
    context: AuthDep,
    db: DbDep,
    settings: SettingsDep,
) -> FavoriteOut:
    require_csrf(request, settings, context.session.csrf_hash)
    return PaperService(db).remove_favorite(user_id=context.user.id, paper_id=paper_id)
