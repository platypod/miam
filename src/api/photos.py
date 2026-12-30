"""Photos of dishes and recipes."""

from uuid import UUID

from fastapi import APIRouter, Request
from fastapi.responses import FileResponse

import photos
from api.deps import CurrentHousehold, error

router = APIRouter(prefix="/api/h/{household_id}/photos")


@router.post("", status_code=201)
async def add_photo(request: Request, household: CurrentHousehold):
    """The body is the image itself. It is kept once a recipe or a dish uses it."""
    data = bytearray()
    async for chunk in request.stream():
        data += chunk
        if len(data) > photos.MAX_BYTES:
            raise error(413, "photo_too_large")
    try:
        async with household.tx() as conn:
            await photos.clean(conn, household.id)
            return {"id": await photos.store(conn, household.id, bytes(data))}
    except photos.NotAPhoto:
        raise error(422, "not_a_photo") from None


@router.get("/{photo_id}")
async def get_photo(photo_id: UUID, household: CurrentHousehold):
    async with household.tx() as conn:
        owner = await conn.fetchval("SELECT household_id FROM photo WHERE id = $1", photo_id)
    file = owner and photos.path(owner, photo_id)
    if not file or not file.is_file():
        raise error(404, "not_found")
    return FileResponse(file, media_type="image/jpeg", headers={"Cache-Control": "private, max-age=86400"})
