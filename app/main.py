from fastapi import FastAPI, HTTPException

from app.chat_history import init_chat_db
from app.rag_pipeline import answer_question
from app.schemas import AskRequest, AskResponse, RetrievedContext

app = FastAPI(title="Python Learning Agent")


@app.on_event("startup")
def startup_event() -> None:
    init_chat_db()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
def ask(request: AskRequest) -> AskResponse:
    try:
        result = answer_question(
            user_query=request.question,
            telegram_user_id=request.telegram_user_id,
            telegram_username=request.telegram_username,
            first_name=request.first_name,
            top_k=request.top_k,
            language=request.language,
            model_name=request.model_name,
        )

        return AskResponse(
            question=result["question"],
            answer=result["answer"],
            contexts=[RetrievedContext(**ctx) for ctx in result["contexts"]],
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e