from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class DocumentTags(BaseModel):
    document_id: Optional[Union[int, float]]=None
    tag_name: str


class ReadDocumentTags(BaseModel):
    document_id: Optional[Union[int, float]]=None
    tag_name: str
    class Config:
        from_attributes = True


class Documents(BaseModel):
    user_id: Optional[Union[int, float]]=None
    title: str
    body: Optional[str]=None
    word_count: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadDocuments(BaseModel):
    user_id: Optional[Union[int, float]]=None
    title: str
    body: Optional[str]=None
    word_count: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class ExportRecords(BaseModel):
    document_id: Optional[Union[int, float]]=None
    format: str
    exported_at_dt: Optional[Any]=None


class ReadExportRecords(BaseModel):
    document_id: Optional[Union[int, float]]=None
    format: str
    exported_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class UserPreferences(BaseModel):
    user_id: Optional[Union[int, float]]=None
    theme: Optional[str]=None
    preferred_font: Optional[str]=None
    font_size: Optional[Union[int, float]]=None
    auto_save_interval: Optional[Union[int, float]]=None
    preferred_page_size: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadUserPreferences(BaseModel):
    user_id: Optional[Union[int, float]]=None
    theme: Optional[str]=None
    preferred_font: Optional[str]=None
    font_size: Optional[Union[int, float]]=None
    auto_save_interval: Optional[Union[int, float]]=None
    preferred_page_size: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Users(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None


class ReadUsers(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True




class PostUsers(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostDocumentTags(BaseModel):
    document_id: Optional[int]=None
    tag_name: str = Field(..., max_length=50)

    class Config:
        from_attributes = True



class PostDocuments(BaseModel):
    user_id: Optional[Union[int, float]]=None
    title: str = Field(..., max_length=100)
    body: Optional[str]=None
    word_count: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutDocumentsId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Optional[Union[int, float]]=None
    title: str = Field(..., max_length=100)
    body: Optional[str]=None
    word_count: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostUserPreferences(BaseModel):
    user_id: Optional[Union[int, float]]=None
    theme: Optional[str]=None
    preferred_font: Optional[str]=None
    font_size: Optional[Union[int, float]]=None
    auto_save_interval: Optional[Union[int, float]]=None
    preferred_page_size: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUserPreferencesId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Optional[Union[int, float]]=None
    theme: Optional[str]=None
    preferred_font: Optional[str]=None
    font_size: Optional[Union[int, float]]=None
    auto_save_interval: Optional[Union[int, float]]=None
    preferred_page_size: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostExportRecords(BaseModel):
    document_id: Optional[Union[int, float]]=None
    format: str = Field(..., max_length=10)
    exported_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutExportRecordsId(BaseModel):
    id: str = Field(..., max_length=100)
    document_id: Optional[Union[int, float]]=None
    format: str = Field(..., max_length=10)
    exported_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutDocumentTagsId(BaseModel):
    id: str = Field(..., max_length=100)
    document_id: Optional[Union[int, float]]=None
    tag_name: str = Field(..., max_length=50)

    class Config:
        from_attributes = True



class PutUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserLogin(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserRegister(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class GetUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetDocumentTagsIdQueryParams(BaseModel):
    """Query parameter validation for get_document_tags_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetDocumentsIdQueryParams(BaseModel):
    """Query parameter validation for get_documents_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteDocumentsIdQueryParams(BaseModel):
    """Query parameter validation for delete_documents_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUserPreferencesIdQueryParams(BaseModel):
    """Query parameter validation for get_user_preferences_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetExportRecordsIdQueryParams(BaseModel):
    """Query parameter validation for get_export_records_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteDocumentTagsIdQueryParams(BaseModel):
    """Query parameter validation for delete_document_tags_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUserPreferencesIdQueryParams(BaseModel):
    """Query parameter validation for delete_user_preferences_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteExportRecordsIdQueryParams(BaseModel):
    """Query parameter validation for delete_export_records_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True
