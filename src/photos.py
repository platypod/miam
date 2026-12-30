"""Photo files. Always re-encoded: smaller, and without the position phones write in them."""

import asyncio
import io
import shutil
from pathlib import Path
from uuid import UUID, uuid4

import asyncpg
from PIL import Image, ImageOps

from config import settings

MAX_BYTES = 15_000_000
SIDE = 1600
FOLDER = Path(settings.data_dir) / "photos"
_one_at_a_time = asyncio.Semaphore(1)  # decoding is what costs memory


class NotAPhoto(Exception):
    pass


def path(household: UUID, photo: UUID) -> Path:
    return FOLDER / str(household) / f"{photo}.jpg"


def _shrink(data: bytes) -> bytes:
    try:
        image = Image.open(io.BytesIO(data), formats=["JPEG", "PNG", "WEBP"])
        # JPEG can be decoded at a reduced size; the others are decoded whole.
        if image.width * image.height > (100_000_000 if image.format == "JPEG" else 20_000_000):
            raise NotAPhoto
        image.draft("RGB", (SIDE, SIDE))
        image = ImageOps.exif_transpose(image)
        image.thumbnail((SIDE, SIDE))
        if image.mode != "RGB":
            image = image.convert("RGBA")
            image = Image.alpha_composite(Image.new("RGBA", image.size, "white"), image).convert("RGB")
        out = io.BytesIO()
        image.save(out, "JPEG", quality=82, optimize=True)
        return out.getvalue()
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as e:
        raise NotAPhoto from e


async def store(conn: asyncpg.Connection, household: UUID, data: bytes) -> UUID:
    async with _one_at_a_time:
        small = await asyncio.to_thread(_shrink, data)
    photo = uuid4()
    file = path(household, photo)
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(small)
    try:
        await conn.execute("INSERT INTO photo (id, household_id) VALUES ($1, $2)", photo, household)
    except BaseException:
        file.unlink(missing_ok=True)
        raise
    return photo


async def copy(conn: asyncpg.Connection, photo: UUID | None, household: UUID) -> UUID | None:
    """Our own copy of a photo we can see."""
    owner = photo and await conn.fetchval("SELECT household_id FROM photo WHERE id = $1", photo)
    if not owner or not path(owner, photo).is_file():
        return None
    return await store(conn, household, path(owner, photo).read_bytes())


async def clean(conn: asyncpg.Connection, household: UUID) -> None:
    """Remove this household's photos that nothing uses: an upload not saved, a deleted dish."""
    for row in await conn.fetch(
        "DELETE FROM photo p WHERE household_id = $1 AND created_at < now() - interval '1 day' "
        "AND NOT EXISTS (SELECT 1 FROM recipe WHERE photo_id = p.id) "
        "AND NOT EXISTS (SELECT 1 FROM dish WHERE photo_id = p.id) RETURNING id", household):
        path(household, row["id"]).unlink(missing_ok=True)


def forget(household: UUID) -> None:
    shutil.rmtree(FOLDER / str(household), ignore_errors=True)
