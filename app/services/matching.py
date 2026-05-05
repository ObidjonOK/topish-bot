"""Anketa namoyishi va kandidat tanlash xizmati.

Repository find_candidate dastlabki saralashni qiladi, bu yerda biz
masofa filtri (Haversine) bo'yicha qo'shimcha tekshiruvni o'tkazamiz —
bu PostgreSQLning PostGIS yo'qligida ham ishlaydi.
"""
from __future__ import annotations

from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.db import repository as repo
from app.db.models import User
from app.utils.geo import distance_km


MAX_TRIES = 12  # PostGIS yo'q — masofa bo'yicha qayta urinish soni


async def next_candidate(s: AsyncSession, viewer: User) -> Optional[User]:
    """Masofa filtri bilan keyingi anketani topadi.

    Agar viewer geo va radiusni belgilamagan bo'lsa, oddiy tanlov.
    """
    if not viewer.search_radius_km or viewer.lat is None or viewer.lon is None:
        return await repo.find_candidate(s, viewer)

    radius = viewer.search_radius_km
    for _ in range(MAX_TRIES):
        cand = await repo.find_candidate(s, viewer)
        if not cand:
            return None
        if cand.lat is None or cand.lon is None:
            # masofasi noma'lum — har ehtimolga qarshi ko'rsatamiz
            return cand
        d = distance_km(viewer.lat, viewer.lon, cand.lat, cand.lon)
        if d is None or d <= radius:
            return cand
        # masofadan tashqari → dislike qo'yib o'tkazib yuboramiz
        await repo.add_reaction(s, viewer.tg_id, cand.tg_id, "dislike")

    # Hammasi radiusdan tashqarida bo'lib chiqdi
    return None
