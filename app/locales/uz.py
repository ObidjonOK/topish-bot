"""O'zbek tilidagi matnlar."""
TEXTS = {
    # umumiy
    "lang_choose": "Tilni tanlang / Выберите язык / Choose your language",
    "lang_set": "✅ Til o'zbek tiliga o'rnatildi.",
    "back_to_menu": "⏹ Menyuga",

    # boshlash
    "welcome_new": (
        "Salom! 👋 Bu tanishuv boti.\n\n"
        "Birinchi navbatda qisqa anketa to'ldiramiz. "
        "Ismingiz nima?"
    ),
    "welcome_back": "Yana xush kelibsiz! Nima bilan shug'ullanamiz?",
    "banned": "⛔️ Sizga botdan foydalanish taqiqlangan.",

    # ro'yxatdan o'tish
    "ask_name": "Ismingiz nima?",
    "name_too_long": "Ism 1–32 belgidan iborat bo'lishi kerak.",
    "ask_gender": "Siz kimsiz?",
    "btn_male": "Yigit",
    "btn_female": "Qiz",
    "ask_age": "Yoshingiz nechida? (16 dan 99 gacha)",
    "age_invalid": "16 dan 99 gacha son kiriting.",
    "ask_looking": "Kimni qidirayapsiz?",
    "btn_look_male": "Yigit",
    "btn_look_female": "Qiz",
    "btn_look_any": "Farqi yo'q",
    "ask_city": "Qaysi shaharda yashaysiz?",
    "city_invalid": "Shahar nomi 1–64 belgi.",
    "ask_geo": (
        "Qidiruvni masofaga ko'ra filtrlash uchun joylashuvingizni ulashing. "
        "Yoki ⏭ tugmasini bosib o'tib yuborishingiz mumkin."
    ),
    "btn_send_geo": "📍 Joylashuvni jo'natish",
    "btn_skip": "⏭ O'tkazib yuborish",
    "ask_bio": "O'zingiz haqida qisqacha yozing (yoki «O'tkazib yuborish»).",
    "bio_too_long": "Maks. 500 belgi.",
    "ask_photos": (
        "Ajoyib! Endi 1 dan 5 tagacha foto/video jo'nating. "
        "Tugatganingizda «✅ Tayyor» bosing."
    ),
    "btn_done": "✅ Tayyor",
    "photo_required": "Avval kamida bitta foto jo'nating.",
    "photos_max": "Maksimum 5 ta media yuklash mumkin.",
    "media_only": "Faqat foto yoki videoni qabul qilaman.",
    "registration_done": "✅ Anketa tayyor! Boshqalarni ko'rishingiz mumkin.",

    # asosiy menyu
    "menu_browse": "👀 Anketalarni ko'rish",
    "menu_my": "👤 Mening anketam",
    "menu_edit": "✏️ Tahrirlash",
    "menu_off": "⏸ Anketani o'chirish",
    "menu_premium": "💎 Premium",
    "menu_settings": "⚙️ Sozlamalar",

    # ko'rish
    "no_more": "Anketalar tugadi 🙃 Keyinroq qaytib keling.",
    "browse_started": "Yoqsa ❤️, yoqmasa 👎. Shikoyat — 🚫.",
    "match_msg": "💞 Bu — {name} bilan moslik!",
    "btn_message": "💬 Yozish",

    # chat
    "chat_started": (
        "💬 Chat boshlandi. Har qanday xabarni suhbatdoshingizga yuboraman. "
        "Tugatish uchun «⏹ Chatni tugatish»."
    ),
    "chat_ended": "Chat tugadi.",
    "chat_partner_left": "Suhbatdosh chatdan chiqdi.",
    "chat_busy": "Bu odam hozir boshqa chatda.",
    "chat_only_match": "Chat faqat o'zaro like bo'lganda ochiladi.",
    "btn_chat_stop": "⏹ Chatni tugatish",
    "relay_unsupported": "Bu turdagi xabarni hali yetkaza olmayman.",
    "delivery_failed": "Yetkazib bo'lmadi — suhbatdosh botni bloklagan bo'lishi mumkin.",

    # shikoyat
    "complain_ask": "Shikoyat sababini qisqacha yozing (yoki «-»):",
    "complain_thanks": "Rahmat, shikoyat moderatorlarga yuborildi.",

    # tahrirlash
    "edit_what": "Nimani o'zgartiramiz?",
    "edit_name": "Ism",
    "edit_age": "Yosh",
    "edit_city": "Shahar",
    "edit_bio": "O'zim haqimda",
    "edit_photos": "Foto/video",
    "edit_looking": "Kimni qidiraman",
    "edit_geo": "Joylashuv",
    "edit_radius": "Qidiruv radiusi",
    "edit_age_range": "Yosh oralig'i",
    "edit_lang": "Til",
    "edit_reset": "Qaytadan to'ldirish",
    "saved": "✅ Saqlandi.",
    "ask_age_range": "Yoshlar oralig'ini «min-max» ko'rinishda yuboring (masalan: 18-30).",
    "age_range_invalid": "Format noto'g'ri. Masalan: 18-30.",
    "ask_radius": "Qidiruv radiusini km da yuboring (0 — chegarasiz).",
    "radius_invalid": "0–10000 oralig'ida son kiriting.",

    # premium
    "premium_intro": (
        "💎 <b>Premium</b>\n\n"
        "• Cheksiz ❤️\n"
        "• Sizni kim like qilganini ko'rish\n"
        "• Anketani 24 soatga ko'tarish (Boost)\n"
        "• Reklamasiz\n\n"
        "Pastdan tarifni tanlang."
    ),
    "premium_week": "1 hafta — {price} ⭐",
    "premium_month": "1 oy — {price} ⭐",
    "premium_boost": "🚀 Boost 24 soat — {price} ⭐",
    "premium_active": "Premium faol: {until} gacha.",
    "premium_inactive": "Premium hali faol emas.",
    "premium_only": "Bu funksiya faqat Premium foydalanuvchilar uchun.",
    "premium_likers_empty": "Sizni hech kim like qilmagan ✋",
    "premium_likers_header": "❤️ Sizni like qilganlar:",
    "boost_done": "🚀 Anketangiz {until} gacha ko'tarilgan.",
    "payment_success": "✅ To'lov qabul qilindi! Premium {until} gacha.",
    "payment_failed": "❌ To'lov amalga oshmadi.",
    "buy_btn": "Sotib olish",

    # off
    "profile_off": "Anketa o'chirildi — sizni boshqalarga ko'rsatmaydi. /start orqali yoqing.",

    # rate-limit
    "too_fast": "⏳ Sekinroq, iltimos.",
}
