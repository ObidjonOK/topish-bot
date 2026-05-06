"""Admin komandalari."""
from __future__ import annotations

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db import repository as repo
from app.utils.format import is_premium

router = Router(name="admin")


def _is_admin(uid: int) -> bool:
    return uid in set(settings.admin_ids)


@router.message(Command("ban"))
async def cmd_ban(msg: Message, session: AsyncSession) -> None:
    if not _is_admin(msg.from_user.id):
        return
    parts = (msg.text or "").split()
    if len(parts) != 2 or not parts[1].lstrip("-").isdigit():
        await msg.answer("Usage: /ban <tg_id>")
        return
    target = int(parts[1])
    user = await repo.get_user(session, target)
    if not user:
        await msg.answer("Not found.")
        return
    await repo.set_field(session, target, is_banned=True, is_active=False)
    await repo.close_complaints_against(session, target)
    await msg.answer(f"✅ User {target} banned.")


@router.message(Command("unban"))
async def cmd_unban(msg: Message, session: AsyncSession) -> None:
    if not _is_admin(msg.from_user.id):
        return
    parts = (msg.text or "").split()
    if len(parts) != 2 or not parts[1].lstrip("-").isdigit():
        await msg.answer("Usage: /unban <tg_id>")
        return
    target = int(parts[1])
    user = await repo.get_user(session, target)
    if not user:
        await msg.answer("Not found.")
        return
    await repo.set_field(session, target, is_banned=False)
    await msg.answer(f"✅ User {target} unbanned.")


@router.message(Command("skip"))
async def cmd_skip(msg: Message, session: AsyncSession) -> None:
    if not _is_admin(msg.from_user.id):
        return
    parts = (msg.text or "").split()
    if len(parts) != 2 or not parts[1].isdigit():
        await msg.answer("Usage: /skip <complaint_id>")
        return
    cid = int(parts[1])
    await repo.close_complaint(session, cid)
    await msg.answer(f"Complaint #{cid} closed.")


@router.message(Command("show"))
async def cmd_show(msg: Message, session: AsyncSession) -> None:
    if not _is_admin(msg.from_user.id):
        return
    parts = (msg.text or "").split()
    if len(parts) != 2 or not parts[1].lstrip("-").isdigit():
        await msg.answer("Usage: /show <tg_id>")
        return
    user = await repo.get_user(session, int(parts[1]))
    if not user:
        await msg.answer("Not found.")
        return
    photos = await repo.get_photos(session, user.tg_id)
    open_c = await repo.count_open_complaints_for(session, user.tg_id)
    cap = (
        f"<b>{user.name}</b>, {user.age} — {user.city}\n"
        f"tg_id: <code>{user.tg_id}</code>\n"
        f'<a href="tg://user?id={user.tg_id}">💬 Foydalanuvchiga yozish</a>\n'
        f"banned: {user.is_banned} | active: {user.is_active}\n"
        f"premium: {is_premium(user)}\n"
        f"open complaints: {open_c}\n"
        f"bio: {user.bio or '—'}"
    )
    if photos:
        p = photos[0]
        if p.media_type == "video":
            await msg.answer_video(p.file_id, caption=cap)
        else:
            await msg.answer_photo(p.file_id, caption=cap)
    else:
        await msg.answer(cap)


@router.message(Command("list"))
async def cmd_list(msg: Message, session: AsyncSession) -> None:
    """Oxirgi 20 ta foydalanuvchi ro'yxati."""
    if not _is_admin(msg.from_user.id):
        return
    try:
        parts = (msg.text or "").split()
        offset = 0
        if len(parts) == 2 and parts[1].isdigit():
            offset = int(parts[1])
        users = await repo.list_recent_users(session, limit=20, offset=offset)
        if not users:
            await msg.answer("Bo'sh.")
            return
        lines = [f"📋 Foydalanuvchilar ({len(users)} ta, offset {offset}):", ""]
        for i, u in enumerate(users, start=1 + offset):
            gender = "👨" if u.gender == "male" else "👩"
            prem = " 💎" if is_premium(u) else ""
            ban = " 🚫" if u.is_banned else ""
            try:
                created = u.created_at.strftime("%Y-%m-%d") if hasattr(u.created_at, "strftime") else str(u.created_at)[:10]
            except Exception:
                created = "?"
            name = (u.name or "—").replace("<", "&lt;").replace(">", "&gt;")
            city = (u.city or "—").replace("<", "&lt;").replace(">", "&gt;")
            # Bosiladigan havola — Telegram chatini ochadi
            link = f'<a href="tg://user?id={u.tg_id}">💬 yozish</a>'
            lines.append(
                f"{i}. {gender} <b>{name}</b>, {u.age} — {city}{prem}{ban}\n"
                f"   {link} · <code>/show {u.tg_id}</code> · {created}"
            )
        lines.append("")
        lines.append(f"Keyingi: <code>/list {offset + 20}</code>")
        text = "\n".join(lines)
        if len(text) > 4000:
            text = text[:4000] + "\n…"
        await msg.answer(text)
    except Exception as e:
        await msg.answer(f"❌ Xato: {type(e).__name__}: {e}")


@router.message(Command("recent"))
async def cmd_recent(msg: Message, bot: Bot, session: AsyncSession) -> None:
    """Oxirgi 5 ta anketani foto bilan ko'rsatadi."""
    if not _is_admin(msg.from_user.id):
        return
    users = await repo.list_recent_users(session, limit=5)
    if not users:
        await msg.answer("Bo'sh.")
        return
    await msg.answer(f"🆕 Oxirgi {len(users)} ta anketa:")
    for u in users:
        photos = await repo.get_photos(session, u.tg_id)
        gender = "👨" if u.gender == "male" else "👩"
        prem = " 💎" if is_premium(u) else ""
        ban = " 🚫" if u.is_banned else ""
        try:
            created = u.created_at.strftime("%Y-%m-%d %H:%M") if hasattr(u.created_at, "strftime") else str(u.created_at)[:16]
        except Exception:
            created = "?"
        cap = (
            f"{gender} <b>{u.name}</b>{prem}{ban}, {u.age} — {u.city}\n"
            f"tg_id: <code>{u.tg_id}</code>\n"
            f'<a href="tg://user?id={u.tg_id}">💬 Yozish</a>\n'
            f"lang: {u.lang} | ro'yxatdan: {created}\n"
            f"bio: {u.bio or '—'}"
        )
        if photos:
            p = photos[0]
            try:
                if p.media_type == "video":
                    await bot.send_video(msg.chat.id, p.file_id, caption=cap)
                else:
                    await bot.send_photo(msg.chat.id, p.file_id, caption=cap)
                continue
            except Exception:
                pass
        await msg.answer(cap)


@router.message(Command("complaints"))
async def cmd_complaints(msg: Message, session: AsyncSession) -> None:
    if not _is_admin(msg.from_user.id):
        return
    rows = await repo.open_complaints(session, limit=10)
    if not rows:
        await msg.answer("No open complaints 🎉")
        return
    lines = [
        f"#{r.id} {r.created_at:%Y-%m-%d %H:%M} | {r.from_id} → {r.to_id} | {r.reason or '—'}"
        for r in rows
    ]
    await msg.answer("Open complaints:\n" + "\n".join(lines))


@router.message(Command("stats"))
async def cmd_stats(msg: Message, session: AsyncSession) -> None:
    if not _is_admin(msg.from_user.id):
        return
    s = await repo.stats(session)
    await msg.answer(
        f"📊 Stats\n"
        f"Users: {s['users_total']} (active: {s['users_active']})\n"
        f"Matches: {s['matches']}\n"
        f"Open complaints: {s['complaints_open']}\n"
        f"Premium now: {s['premium_now']}"
    )


@router.message(Command("grant"))
async def cmd_grant(msg: Message, session: AsyncSession) -> None:
    """/grant <tg_id> <days> — admin tomonidan premium berish."""
    if not _is_admin(msg.from_user.id):
        return
    parts = (msg.text or "").split()
    if len(parts) != 3 or not parts[1].lstrip("-").isdigit() or not parts[2].isdigit():
        await msg.answer("Usage: /grant <tg_id> <days>")
        return
    target = int(parts[1])
    days = int(parts[2])
    user = await repo.get_user(session, target)
    if not user:
        await msg.answer("Not found.")
        return
    until = await repo.extend_premium(session, target, days=days)
    await msg.answer(f"✅ Premium for {target} until {until:%Y-%m-%d %H:%M}.")
