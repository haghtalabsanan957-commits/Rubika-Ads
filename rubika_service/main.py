import asyncio, inspect, os, re, time
from typing import Any
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field
from rubka import Robot

app = FastAPI(title="Rubika Ads Bridge", docs_url=None, redoc_url=None)
INTERNAL_SECRET = os.environ.get("RUBIKA_BRIDGE_SECRET", "")

class ConnectPayload(BaseModel):
    token: str = Field(min_length=12, max_length=500)

class SendPayload(BaseModel):
    token: str = Field(min_length=12, max_length=500)
    chat_ids: list[str] = Field(min_length=1, max_length=10)
    text: str = Field(min_length=1, max_length=3500)
    kind: str = "text"
    media: str | None = None
    consent_confirmed: bool = False

def protect(secret: str):
    if not INTERNAL_SECRET or secret != INTERNAL_SECRET:
        raise HTTPException(status_code=401, detail="Unauthorized")

async def call(method, *args, **kwargs):
    result = method(*args, **kwargs)
    return await result if inspect.isawaitable(result) else result

def make_bot(token: str):
    return Robot(token=token)

@app.get("/healthz")
async def health():
    return {"ok": True, "library": "rubka"}

@app.post("/internal/validate")
async def validate(data: ConnectPayload, x_internal_secret: str = Header(default="")):
    protect(x_internal_secret)
    try:
        bot = make_bot(data.token)
        me = await call(bot.get_me)
        if hasattr(bot, "close"):
            await call(bot.close)
        return {"ok": True, "bot": me if isinstance(me, dict) else str(me)}
    except Exception:
        raise HTTPException(status_code=400, detail="توکن روبیکا معتبر نیست یا ارتباط با Bot API برقرار نشد.")

@app.post("/internal/send")
async def send(data: SendPayload, x_internal_secret: str = Header(default="")):
    protect(x_internal_secret)
    if not data.consent_confirmed:
        raise HTTPException(status_code=400, detail="تأیید مجوز دریافت تبلیغ برای گروه‌ها الزامی است.")
    if data.kind not in {"text", "image", "video"}:
        raise HTTPException(status_code=400, detail="نوع محتوا پشتیبانی نمی‌شود.")
    if data.kind != "text" and (not data.media or not data.media.startswith("https://")):
        raise HTTPException(status_code=400, detail="رسانه باید آدرس HTTPS داشته باشد.")
    if len(set(data.chat_ids)) != len(data.chat_ids):
        raise HTTPException(status_code=400, detail="شناسه گروه تکراری است.")
    bot = make_bot(data.token)
    results = []
    for index, chat_id in enumerate(data.chat_ids):
        if not re.fullmatch(r"[A-Za-z0-9_\-]{4,100}", chat_id):
            results.append({"chat_id": chat_id, "ok": False, "error": "شناسه گروه نامعتبر"})
            continue
        try:
            if data.kind == "text":
                await call(bot.send_message, chat_id=chat_id, text=data.text)
            elif data.kind == "image":
                await call(bot.send_image, chat_id=chat_id, path=data.media, text=data.text)
            else:
                # The Rubka method reference documents send_document for file uploads.
                await call(bot.send_document, chat_id=chat_id, path=data.media, text=data.text, file_name="advertisement.mp4")
            results.append({"chat_id": chat_id, "ok": True})
        except Exception as exc:
            results.append({"chat_id": chat_id, "ok": False, "error": str(exc)[:180]})
        if index < len(data.chat_ids) - 1:
            await asyncio.sleep(30)
    if hasattr(bot, "close"):
        try: await call(bot.close)
        except Exception: pass
    return {"ok": all(x["ok"] for x in results), "results": results}
