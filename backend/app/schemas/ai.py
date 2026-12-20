from pydantic import BaseModel


class SummarizeResponse(BaseModel):
    summary: str


class DraftReplyResponse(BaseModel):
    draft: str
