from fastapi import APIRouter, Request, HTTPException, Depends
from fastapi.responses import StreamingResponse
from app.schemas.chat import ChatCompletionRequest, ChatCompletionResponse
from app.services.proxy import ProxyService
from app.core.dependencies import get_current_api_key
from app.models.database import APIKey
import json

router = APIRouter()


@router.post("/v1/chat/completions")
async def chat_completions(
    request: Request,
    body: ChatCompletionRequest,
    api_key: APIKey = Depends(get_current_api_key),
):
    proxy_service = ProxyService(request.app.state.session)

    try:
        if body.stream:
            return StreamingResponse(
                proxy_service.stream_chat(body, api_key),
                media_type="text/event-stream",
            )
        else:
            result = await proxy_service.chat_completions(body, api_key)
            return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/v1/completions")
async def completions(
    request: Request,
    body: dict,
    api_key: APIKey = Depends(get_current_api_key),
):
    raise HTTPException(status_code=501, detail="Not implemented yet")


@router.post("/v1/embeddings")
async def embeddings(
    request: Request,
    body: dict,
    api_key: APIKey = Depends(get_current_api_key),
):
    raise HTTPException(status_code=501, detail="Not implemented yet")


@router.get("/v1/models")
async def list_models(api_key: APIKey = Depends(get_current_api_key)):
    proxy_service = ProxyService(request.app.state.session)
    return await proxy_service.list_models(api_key)
