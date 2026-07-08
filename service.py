from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from loguru import logger
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse, StreamingResponse
import models, schemas
import boto3
import jwt
from datetime import datetime, timezone, date, time
import requests
import math
import os
import json
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from agents import (
    Agent,
    Runner,
    RunConfig,
    ModelSettings,
    InputGuardrail,
    OutputGuardrail,
)
import agent_session_store as store


load_dotenv()


def convert_to_datetime(date_string):
    if isinstance(date_string, datetime):
        return date_string
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


class SessionStoreAdapter:

    def load_session(self, session_id: str) -> dict:
        return store.load_session_memory(session_id)

    def save_session(self, session_id: str, data: dict) -> None:
        store.save_session_memory(session_id, data)


_memory_adapter = SessionStoreAdapter()


async def agent_create_session(body: str):
    """Start a new chat session."""
    meta = store.create_session(title=body, session_id=body)
    return meta


async def agent_get_history(session_id: str):
    """Return the human-readable message history for a session."""
    if not store.get_session(session_id):
        raise HTTPException(404, "Session not found")
    messages = store.get_chat_history(session_id)
    return {"session_id": session_id, "messages": messages}


async def _agent_generate_title(
    first_message: str, run_config: RunConfig, agent: Agent
) -> str:
    """Ask the LLM for a short 4-word session title from the first user message."""
    try:
        result = await asyncio.wait_for(
            Runner.run(
                agent,
                f"Give a 4-word title (no quotes, no punctuation) that summarises this message: {first_message[:300]}",
                run_config=run_config,
            ),
            timeout=15,
        )
        title = str(result.final_output).strip()[:60]
        return title if title else first_message[:40]
    except Exception:
        return first_message[:40]


async def get_platform_auth_package_mayson_sso_auth_callback(
    request: Request,
    db: Session,
):

    user_identity: str = "i"

    user_password: str = "top_secret_area_51"

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(user_password)

    # get user email from request

    try:
        param_obj = dict(request.query_params)

        not_found_page = "https://mayson.dev/not-found"
        user_identity = param_obj.get(
            "user_email", "no-user-identity-received-from-backend"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))
    has_a_record = query.count() > 0

    if has_a_record:
        pass

    else:

        record_to_be_added = {"email": user_identity, "password": encrypt_pass}
        new_users = models.Users(**record_to_be_added)
        db.add(new_users)
        db.commit()
        db.refresh(new_users)
        post_user_record = new_users.to_dict()

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """I6xZFdn7Aqewd_I3VMtkOvXisioGt0dB07bAcUaBM3g="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    # define client

    try:
        request_token = generated_jwt or "no-generated-jwt"
        request_provider = param_obj.get("provider", "no-provider-from-backend")
        final_url = f'{param_obj.get("frontend-redirect", not_found_page)}?token={request_token}&provider={request_provider}'

        return RedirectResponse(url=final_url)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def get_users(
    request: Request,
    db: Session,
):

    query = db.query(models.Users)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_all": users_all},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_login_google(
    request: Request,
    db: Session,
):

    # define client

    try:
        import httpx

        async def google_login():
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": "Bearer v4.public.eyJlbWFpbF9pZCI6ICJzaGl2YW0wOTg1QG1heXNvbi5kZXYiLCAidXNlcl9pZCI6ICI3MjQ1MmNkNmFkOWY0MTdjOWM3YTNkMDY1NzhmYTI3MCIsICJvcmdfaWQiOiAiTkEiLCAic3RhdGUiOiAic2lnbnVwIiwgInJvbGVfbmFtZSI6ICJOQSIsICJyb2xlX2lkIjogIk5BIiwgInBsYW5faWQiOiAiMTAxIiwgImFjY291bnRfdmVyaWZpZWQiOiAiMSIsICJhY2NvdW50X3N0YXR1cyI6ICIwIiwgInVzZXJfbmFtZSI6ICI3MjQ1MmNkNmFkOWY0MTdjOWM3YTNkMDY1NzhmYTI3MCIsICJzaWdudXBfcXVlc3Rpb24iOiAzLCAidG9rZW5fbGltaXQiOiBudWxsLCAidG9rZW5fdHlwZSI6ICJhY2Nlc3MiLCAiZXhwIjogMTc4NDA5NTY4NiwgImV4cGlyeV90aW1lIjogMTc4NDA5NTY4Nn1dGNg1IKOkmI4UeiHxXXDDMNrlfJTHDxNNIhK0xGqhfl7yUzXUVu9AfGSkgfkq1E4w_10BY5CD1YJnyNJxDv4A",
                    "Content-Type": "application/json",
                }

                res = await client.get(
                    "https://api.beemerbenzbentley.site/sigma/api/v1/sso/auth/google/login?collection_id=coll_ebfb01011fa84782b36f8421cedd75c2",
                    headers=headers,
                )

            res.raise_for_status()

            try:
                response_obj = dict(res.json())
                final_url = response_obj.get("value")
                return final_url
            except Exception as e:
                return f"https://mayson.dev/not-found?reason={str(e)}"

        return RedirectResponse(url=await google_login())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def get_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    users_one = query.first()

    users_one = (
        (users_one.to_dict() if hasattr(users_one, "to_dict") else vars(users_one))
        if users_one
        else users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_one": users_one},
    }
    return res


async def post_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostUsers,
):
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "password": password,
        "created_at_dt": created_at_dt,
    }
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    users_inserted_record = new_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_inserted_record": users_inserted_record},
    }
    return res


async def get_document_tags(
    request: Request,
    db: Session,
):

    query = db.query(models.DocumentTags)

    document_tags_all = query.all()
    document_tags_all = (
        [new_data.to_dict() for new_data in document_tags_all]
        if document_tags_all
        else document_tags_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"document_tags_all": document_tags_all},
    }
    return res


async def get_document_tags_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.DocumentTags)
    query = query.filter(and_(models.DocumentTags.id == id))

    document_tags_one = query.first()

    document_tags_one = (
        (
            document_tags_one.to_dict()
            if hasattr(document_tags_one, "to_dict")
            else vars(document_tags_one)
        )
        if document_tags_one
        else document_tags_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"document_tags_one": document_tags_one},
    }
    return res


async def post_document_tags(
    request: Request,
    db: Session,
    raw_data: schemas.PostDocumentTags,
):
    document_id: Union[int, float] = raw_data.document_id
    tag_name: str = raw_data.tag_name

    record_to_be_added = {"tag_name": tag_name, "document_id": document_id}
    new_document_tags = models.DocumentTags(**record_to_be_added)
    db.add(new_document_tags)
    db.commit()
    db.refresh(new_document_tags)
    document_tags_inserted_record = new_document_tags.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"document_tags_inserted_record": document_tags_inserted_record},
    }
    return res


async def get_documents(
    request: Request,
    db: Session,
):

    query = db.query(models.Documents)

    documents_all = query.all()
    documents_all = (
        [new_data.to_dict() for new_data in documents_all]
        if documents_all
        else documents_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"documents_all": documents_all},
    }
    return res


async def get_documents_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Documents)
    query = query.filter(and_(models.Documents.id == id))

    documents_one = query.first()

    documents_one = (
        (
            documents_one.to_dict()
            if hasattr(documents_one, "to_dict")
            else vars(documents_one)
        )
        if documents_one
        else documents_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"documents_one": documents_one},
    }
    return res


async def post_documents(
    request: Request,
    db: Session,
    raw_data: schemas.PostDocuments,
):
    user_id: Union[int, float] = raw_data.user_id
    title: str = raw_data.title
    body: str = raw_data.body
    word_count: Union[int, float] = raw_data.word_count
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "body": body,
        "title": title,
        "user_id": user_id,
        "word_count": word_count,
        "created_at_dt": created_at_dt,
        "updated_at_dt": updated_at_dt,
    }
    new_documents = models.Documents(**record_to_be_added)
    db.add(new_documents)
    db.commit()
    db.refresh(new_documents)
    documents_inserted_record = new_documents.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"documents_inserted_record": documents_inserted_record},
    }
    return res


async def put_documents_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutDocumentsId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    title: str = raw_data.title
    body: str = raw_data.body
    word_count: Union[int, float] = raw_data.word_count
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.Documents)
    query = query.filter(and_(models.Documents.id == id))
    documents_edited_record = query.first()

    if documents_edited_record:
        for key, value in {
            "id": id,
            "body": body,
            "title": title,
            "user_id": user_id,
            "word_count": word_count,
            "created_at_dt": created_at_dt,
            "updated_at_dt": updated_at_dt,
        }.items():
            setattr(documents_edited_record, key, value)

        db.commit()

        db.refresh(documents_edited_record)

        documents_edited_record = (
            documents_edited_record.to_dict()
            if hasattr(documents_edited_record, "to_dict")
            else vars(documents_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"documents_edited_record": documents_edited_record},
    }
    return res


async def delete_documents_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Documents)
    query = query.filter(and_(models.Documents.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        documents_deleted = record_to_delete.to_dict()
    else:
        documents_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"documents_deleted": documents_deleted},
    }
    return res


async def get_user_preferences(
    request: Request,
    db: Session,
):

    query = db.query(models.UserPreferences)

    user_preferences_all = query.all()
    user_preferences_all = (
        [new_data.to_dict() for new_data in user_preferences_all]
        if user_preferences_all
        else user_preferences_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_preferences_all": user_preferences_all},
    }
    return res


async def get_user_preferences_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.UserPreferences)
    query = query.filter(and_(models.UserPreferences.id == id))

    user_preferences_one = query.first()

    user_preferences_one = (
        (
            user_preferences_one.to_dict()
            if hasattr(user_preferences_one, "to_dict")
            else vars(user_preferences_one)
        )
        if user_preferences_one
        else user_preferences_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_preferences_one": user_preferences_one},
    }
    return res


async def post_user_preferences(
    request: Request,
    db: Session,
    raw_data: schemas.PostUserPreferences,
):
    user_id: Union[int, float] = raw_data.user_id
    theme: str = raw_data.theme
    preferred_font: str = raw_data.preferred_font
    font_size: Union[int, float] = raw_data.font_size
    auto_save_interval: Union[int, float] = raw_data.auto_save_interval
    preferred_page_size: str = raw_data.preferred_page_size
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "theme": theme,
        "user_id": user_id,
        "font_size": font_size,
        "created_at_dt": created_at_dt,
        "updated_at_dt": updated_at_dt,
        "preferred_font": preferred_font,
        "auto_save_interval": auto_save_interval,
        "preferred_page_size": preferred_page_size,
    }
    new_user_preferences = models.UserPreferences(**record_to_be_added)
    db.add(new_user_preferences)
    db.commit()
    db.refresh(new_user_preferences)
    user_preferences_inserted_record = new_user_preferences.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_preferences_inserted_record": user_preferences_inserted_record},
    }
    return res


async def put_user_preferences_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUserPreferencesId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    theme: str = raw_data.theme
    preferred_font: str = raw_data.preferred_font
    font_size: Union[int, float] = raw_data.font_size
    auto_save_interval: Union[int, float] = raw_data.auto_save_interval
    preferred_page_size: str = raw_data.preferred_page_size
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.UserPreferences)
    query = query.filter(and_(models.UserPreferences.id == id))
    user_preferences_edited_record = query.first()

    if user_preferences_edited_record:
        for key, value in {
            "id": id,
            "theme": theme,
            "user_id": user_id,
            "font_size": font_size,
            "created_at_dt": created_at_dt,
            "updated_at_dt": updated_at_dt,
            "preferred_font": preferred_font,
            "auto_save_interval": auto_save_interval,
            "preferred_page_size": preferred_page_size,
        }.items():
            setattr(user_preferences_edited_record, key, value)

        db.commit()

        db.refresh(user_preferences_edited_record)

        user_preferences_edited_record = (
            user_preferences_edited_record.to_dict()
            if hasattr(user_preferences_edited_record, "to_dict")
            else vars(user_preferences_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_preferences_edited_record": user_preferences_edited_record},
    }
    return res


async def get_export_records(
    request: Request,
    db: Session,
):

    query = db.query(models.ExportRecords)

    export_records_all = query.all()
    export_records_all = (
        [new_data.to_dict() for new_data in export_records_all]
        if export_records_all
        else export_records_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"export_records_all": export_records_all},
    }
    return res


async def get_export_records_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.ExportRecords)
    query = query.filter(and_(models.ExportRecords.id == id))

    export_records_one = query.first()

    export_records_one = (
        (
            export_records_one.to_dict()
            if hasattr(export_records_one, "to_dict")
            else vars(export_records_one)
        )
        if export_records_one
        else export_records_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"export_records_one": export_records_one},
    }
    return res


async def post_export_records(
    request: Request,
    db: Session,
    raw_data: schemas.PostExportRecords,
):
    document_id: Union[int, float] = raw_data.document_id
    format: str = raw_data.format
    exported_at_dt: str = convert_to_datetime(raw_data.exported_at_dt)

    record_to_be_added = {
        "format": format,
        "document_id": document_id,
        "exported_at_dt": exported_at_dt,
    }
    new_export_records = models.ExportRecords(**record_to_be_added)
    db.add(new_export_records)
    db.commit()
    db.refresh(new_export_records)
    export_records_inserted_record = new_export_records.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"export_records_inserted_record": export_records_inserted_record},
    }
    return res


async def put_export_records_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutExportRecordsId,
):
    id: str = raw_data.id
    document_id: Union[int, float] = raw_data.document_id
    format: str = raw_data.format
    exported_at_dt: str = convert_to_datetime(raw_data.exported_at_dt)

    query = db.query(models.ExportRecords)
    query = query.filter(and_(models.ExportRecords.id == id))
    export_records_edited_record = query.first()

    if export_records_edited_record:
        for key, value in {
            "id": id,
            "format": format,
            "document_id": document_id,
            "exported_at_dt": exported_at_dt,
        }.items():
            setattr(export_records_edited_record, key, value)

        db.commit()

        db.refresh(export_records_edited_record)

        export_records_edited_record = (
            export_records_edited_record.to_dict()
            if hasattr(export_records_edited_record, "to_dict")
            else vars(export_records_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"export_records_edited_record": export_records_edited_record},
    }
    return res


async def put_document_tags_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutDocumentTagsId,
):
    id: str = raw_data.id
    document_id: Union[int, float] = raw_data.document_id
    tag_name: str = raw_data.tag_name

    query = db.query(models.DocumentTags)
    query = query.filter(and_(models.DocumentTags.id == id))
    document_tags_edited_record = query.first()

    if document_tags_edited_record:
        for key, value in {
            "id": id,
            "tag_name": tag_name,
            "document_id": document_id,
        }.items():
            setattr(document_tags_edited_record, key, value)

        db.commit()

        db.refresh(document_tags_edited_record)

        document_tags_edited_record = (
            document_tags_edited_record.to_dict()
            if hasattr(document_tags_edited_record, "to_dict")
            else vars(document_tags_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"document_tags_edited_record": document_tags_edited_record},
    }
    return res


async def delete_document_tags_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.DocumentTags)
    query = query.filter(and_(models.DocumentTags.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        document_tags_deleted = record_to_delete.to_dict()
    else:
        document_tags_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"document_tags_deleted": document_tags_deleted},
    }
    return res


async def put_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUsersId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))
    users_edited_record = query.first()

    if users_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "password": password,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(users_edited_record, key, value)

        db.commit()

        db.refresh(users_edited_record)

        users_edited_record = (
            users_edited_record.to_dict()
            if hasattr(users_edited_record, "to_dict")
            else vars(users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_edited_record": users_edited_record},
    }
    return res


async def delete_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        users_deleted = record_to_delete.to_dict()
    else:
        users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_deleted": users_deleted},
    }
    return res


async def delete_user_preferences_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.UserPreferences)
    query = query.filter(and_(models.UserPreferences.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        user_preferences_deleted = record_to_delete.to_dict()
    else:
        user_preferences_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_preferences_deleted": user_preferences_deleted},
    }
    return res


async def delete_export_records_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.ExportRecords)
    query = query.filter(and_(models.ExportRecords.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        export_records_deleted = record_to_delete.to_dict()
    else:
        export_records_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"export_records_deleted": export_records_deleted},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserLogin,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    oneRecord = query.first()

    oneRecord = (
        (oneRecord.to_dict() if hasattr(oneRecord, "to_dict") else vars(oneRecord))
        if oneRecord
        else oneRecord
    )

    if oneRecord:
        from passlib.hash import md5_crypt

        password_hash_mayson = oneRecord["password"]
        password_valid = md5_crypt.verify(password, password_hash_mayson)
        if password_valid:
            validated_password = True
        else:
            validated_password = False
    else:
        validated_password = False

    login_status: str = "Login initiated"

    if validated_password:

        login_status = "Login success"

    else:

        raise HTTPException(status_code=401, detail="Bad credentials.")

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """I6xZFdn7Aqewd_I3VMtkOvXisioGt0dB07bAcUaBM3g="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    login_status = "Login successful"

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"jwt": generated_jwt, "login_status": login_status},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_me(
    request: Request,
    db: Session,
):

    # get auth header

    try:
        auth_header = request.headers.get("authorization")
        auth_header = (
            auth_header[7:]
            if auth_header and auth_header.lower().startswith("bearer ")
            else auth_header
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    import jwt

    try:
        user_profile = jwt.decode(
            auth_header,
            """I6xZFdn7Aqewd_I3VMtkOvXisioGt0dB07bAcUaBM3g=""",
            algorithms=["HS256"],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token.")

    # profile_data = user_profile["data"]

    try:
        profile_data = user_profile["data"]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"user_profile": profile_data},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_register(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserRegister,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    existing_record = query.first()

    existing_record = (
        (
            existing_record.to_dict()
            if hasattr(existing_record, "to_dict")
            else vars(existing_record)
        )
        if existing_record
        else existing_record
    )

    if existing_record:

        raise HTTPException(status_code=400, detail="User already exists.")
    else:
        pass

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(password)

    record_to_be_added = {"email": email, "password": encrypt_pass}
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    post_user_record = new_users.to_dict()

    res = {"status": 200, "message": "User registered successfully", "data": {}}
    return res
