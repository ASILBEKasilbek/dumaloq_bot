from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from database import list_videos, delete_video, save_video
from keyboards import get_saved_item_keyboard

router = Router()

LAST_RESULT = {}


@router.message(F.text == "📁 Saqlanganlar")
async def show_saved(message: Message):
    user_id = message.from_user.id
    rows = await list_videos(user_id)
    
    if not rows:
        await message.answer("📁 Hozircha saqlangan videolaringiz yo'q.")
        return
    
    await message.answer(f"📁 <b>Saqlangan videolar:</b> {len(rows)} ta", parse_mode="HTML")
    
    for vid, media_type, file_id, created_at in rows:
        if media_type == "video_note":
            await message.answer_video_note(
                video_note=file_id,
                reply_markup=get_saved_item_keyboard(vid)
            )
        else:
            await message.answer_video(
                video=file_id,
                caption=f"🗓 {created_at}",
                reply_markup=get_saved_item_keyboard(vid)
            )


@router.callback_query(F.data == "save:last")
async def save_last_result(call: CallbackQuery):
    user_id = call.from_user.id
    
    if user_id not in LAST_RESULT:
        await call.answer("⚠️ Saqlash uchun video topilmadi", show_alert=True)
        return
    
    media_type, file_id = LAST_RESULT[user_id]
    video_id = await save_video(user_id, media_type, file_id)
    
    await call.answer("✅ Saqlandi!")
    
    try:
        await call.message.edit_reply_markup(
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text=f"✅ Saqlandi (ID: {video_id})", callback_data="noop")]
            ])
        )
    except Exception:
        pass


@router.callback_query(F.data.startswith("delete_saved:"))
async def delete_saved_item(call: CallbackQuery):
    user_id = call.from_user.id
    video_id = int(call.data.split(":")[1])
    
    ok = await delete_video(user_id, video_id)
    
    await call.answer("✅ O'chirildi" if ok else "❌ Topilmadi", show_alert=not ok)
    
    if ok:
        try:
            await call.message.delete()
        except Exception:
            pass


@router.callback_query(F.data == "delmsg")
async def delete_message(call: CallbackQuery):
    try:
        await call.message.delete()
    except Exception:
        pass
    await call.answer("✅ O'chirildi")


@router.callback_query(F.data == "noop")
async def noop(call: CallbackQuery):
    await call.answer()
