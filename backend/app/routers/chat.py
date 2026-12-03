import json
import uuid
from collections import defaultdict

import jwt
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    Request,
    WebSocket,
    WebSocketDisconnect,
)
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, get_db
from app.core.locale import resolve_locale
from app.core.security import decode_access_token
from app.db.session import async_session_factory
from app.models.chat import ChatMessage, ChatThread
from app.models.identity import User
from app.schemas.chat import (
    ChatMessageOut,
    ChatThreadDetailOut,
    ChatThreadOut,
    CreateChatThreadRequest,
    SendChatMessageRequest,
)
from app.services import chat as chat_service

router = APIRouter(prefix="/chat", tags=["chat"])


class _ThreadConnectionManager:
    def __init__(self) -> None:
        self._rooms: dict[str, list[tuple[WebSocket, str]]] = defaultdict(list)

    async def connect(self, thread_id: str, ws: WebSocket, viewer_locale: str) -> None:
        await ws.accept()
        self._rooms[thread_id].append((ws, viewer_locale))

    def disconnect(self, thread_id: str, ws: WebSocket) -> None:
        room = self._rooms.get(thread_id)
        if not room:
            return
        self._rooms[thread_id] = [(sock, loc) for sock, loc in room if sock is not ws]
        if not self._rooms[thread_id]:
            del self._rooms[thread_id]

    async def broadcast_message(self, thread: ChatThread, message: ChatMessage) -> None:
        room = list(self._rooms.get(str(thread.id), []))
        dead: list[WebSocket] = []
        for sock, viewer_locale in room:
            try:
                out = _message_to_out(
                    message,
                    thread=thread,
                    viewer_id=None,
                    viewer_locale=viewer_locale,
                )
                await sock.send_text(json.dumps({"type": "message", "message": out.model_dump(mode="json")}))
            except Exception:  # noqa: BLE001
                dead.append(sock)
        for sock in dead:
            self.disconnect(str(thread.id), sock)


manager = _ThreadConnectionManager()


def _message_to_out(
    msg: ChatMessage,
    *,
    thread: ChatThread,
    viewer_id: uuid.UUID | None,
    viewer_locale: str,
) -> ChatMessageOut:
    translations = dict(msg.translations_json or {})
    translated = translations.get(viewer_locale) or msg.original_text
    order_number = thread.order.order_number if thread.order else None
    localized_alias = chat_service.localized_sender_alias(
        msg.sender_role, thread.country_code, viewer_locale, order_number
    )
    return ChatMessageOut(
        id=msg.id,
        thread_id=msg.thread_id,
        sender_id=msg.sender_id,
        sender_role=msg.sender_role,
        sender_alias=localized_alias,
        is_mine=(viewer_id is not None and msg.sender_id == viewer_id),
        source_language=msg.source_language,
        original_text=msg.original_text,
        translated_text=translated,
        translations=translations,
        translation_status=msg.translation_status,
        quoted_unit_price_usd=msg.quoted_unit_price_usd,
        quoted_moq=msg.quoted_moq,
        attachment_url=msg.attachment_url,
        created_at=msg.created_at,
    )


def _thread_to_out(thread: ChatThread, *, viewer: User, viewer_locale: str) -> ChatThreadOut:
    last_msg = thread.messages[-1] if thread.messages else None
    preview = None
    if last_msg is not None:
        preview = (last_msg.translations_json or {}).get(viewer_locale) or last_msg.original_text
    return ChatThreadOut(
        id=thread.id,
        thread_type=thread.thread_type,
        status=thread.status,
        country_code=thread.country_code,
        subject=thread.subject,
        product_id=thread.product_id,
        product_name=thread.product.name if thread.product else None,
        order_id=thread.order_id,
        order_number=thread.order.order_number if thread.order else None,
        counterpart_alias=chat_service.counterpart_alias_for_viewer(thread, viewer, viewer_locale),
        message_count=len(thread.messages),
        last_message_preview=preview,
        last_message_at=thread.last_message_at,
        created_at=thread.created_at,
    )


@router.get("/threads", response_model=list[ChatThreadOut])
async def list_threads(
    request: Request,
    lang: str | None = None,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[ChatThreadOut]:
    locale = resolve_locale(request, user, lang)
    threads = await chat_service.list_threads_for_user(db, user)
    return [_thread_to_out(t, viewer=user, viewer_locale=locale) for t in threads]


@router.post("/threads", response_model=ChatThreadDetailOut, status_code=201)
async def create_thread(
    payload: CreateChatThreadRequest,
    request: Request,
    lang: str | None = None,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ChatThreadDetailOut:
    locale = resolve_locale(request, user, lang)
    try:
        thread = await chat_service.create_or_get_thread(
            db,
            user=user,
            thread_type=payload.thread_type,
            product_id=payload.product_id,
            order_id=payload.order_id,
            country_code=payload.country_code,
            subject=payload.subject,
            initial_message=payload.initial_message,
            source_language=payload.source_language,
        )
    except chat_service.ChatNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except chat_service.ChatAccessDeniedError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc

    return ChatThreadDetailOut(
        thread=_thread_to_out(thread, viewer=user, viewer_locale=locale),
        messages=[
            _message_to_out(m, thread=thread, viewer_id=user.id, viewer_locale=locale)
            for m in thread.messages
        ],
    )


@router.get("/threads/{thread_id}/messages", response_model=ChatThreadDetailOut)
async def get_thread_messages(
    thread_id: uuid.UUID,
    request: Request,
    lang: str | None = None,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ChatThreadDetailOut:
    locale = resolve_locale(request, user, lang)
    try:
        thread = await chat_service.get_thread_with_messages(db, thread_id, user)
    except chat_service.ChatNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except chat_service.ChatAccessDeniedError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc

    return ChatThreadDetailOut(
        thread=_thread_to_out(thread, viewer=user, viewer_locale=locale),
        messages=[
            _message_to_out(m, thread=thread, viewer_id=user.id, viewer_locale=locale)
            for m in thread.messages
        ],
    )


@router.post("/threads/{thread_id}/messages", response_model=ChatMessageOut, status_code=201)
async def send_message(
    thread_id: uuid.UUID,
    payload: SendChatMessageRequest,
    request: Request,
    lang: str | None = None,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ChatMessageOut:
    locale = resolve_locale(request, user, lang)
    try:
        thread, message = await chat_service.add_message(
            db,
            thread_id=thread_id,
            user=user,
            body=payload.body,
            source_language=payload.source_language,
            quoted_unit_price_usd=payload.quoted_unit_price_usd,
            quoted_moq=payload.quoted_moq,
        )
    except chat_service.ChatNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except chat_service.ChatAccessDeniedError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except chat_service.ChatValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    await manager.broadcast_message(thread, message)
    return _message_to_out(message, thread=thread, viewer_id=user.id, viewer_locale=locale)


@router.post("/threads/{thread_id}/close", response_model=ChatThreadOut)
async def close_thread(
    thread_id: uuid.UUID,
    request: Request,
    lang: str | None = None,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ChatThreadOut:
    locale = resolve_locale(request, user, lang)
    try:
        thread = await chat_service.close_thread(db, thread_id=thread_id, user=user)
    except chat_service.ChatNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except chat_service.ChatAccessDeniedError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    return _thread_to_out(thread, viewer=user, viewer_locale=locale)


@router.websocket("/ws/{thread_id}")
async def chat_websocket(
    websocket: WebSocket,
    thread_id: uuid.UUID,
    token: str = Query(...),
    lang: str | None = Query(default=None),
) -> None:
    try:
        user_id, session_version = decode_access_token(token)
    except jwt.PyJWTError:
        await websocket.close(code=4001)
        return

    async with async_session_factory() as db:
        user = await db.get(User, user_id)
        if user is None or not user.is_active or user.session_version != session_version:
            await websocket.close(code=4001)
            return
        try:
            await chat_service.get_thread_with_messages(db, thread_id, user)
        except (chat_service.ChatNotFoundError, chat_service.ChatAccessDeniedError):
            await websocket.close(code=4003)
            return

    viewer_locale = resolve_locale(None, user, lang)
    await manager.connect(str(thread_id), websocket, viewer_locale)
    try:
        while True:
            raw = await websocket.receive_text()
            async with async_session_factory() as db:
                current_user = await db.get(User, user_id)
                if (
                    current_user is None
                    or not current_user.is_active
                    or current_user.session_version != session_version
                ):
                    await websocket.close(code=4001)
                    return
            try:
                data = json.loads(raw)
                body = str(data.get("body", "")).strip()
                src_lang = data.get("source_language")
            except (ValueError, TypeError):
                continue
            if not body:
                continue
            async with async_session_factory() as db:
                db_user = await db.get(User, user_id)
                if db_user is None or not db_user.is_active or db_user.session_version != session_version:
                    await websocket.close(code=4001)
                    return
                thread, msg = await chat_service.add_message(
                    db,
                    thread_id=thread_id,
                    user=db_user,
                    body=body,
                    source_language=src_lang,
                )
                await manager.broadcast_message(thread, msg)
    except WebSocketDisconnect:
        manager.disconnect(str(thread_id), websocket)
