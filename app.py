import os
import tempfile
from pathlib import Path
from typing import Literal

import requests
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(title="心理咨询语音对话")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

SYSTEM_PROMPT = (
    "你是一位顶级学生心理咨询师和心理疗愈师。"
    "请以温暖、共情、专业、循证的方式回应学生。"
    "先共情，再澄清，再给出可执行建议。"
    "回复必须简短自然，每次不超过40个汉字。"
    "避免说教，避免诊断标签化，优先提供安全、具体、可操作的方法。"
)

HTTP = requests.Session()


class ChatRequest(BaseModel):
    provider: Literal["deepseek", "zhipu"]
    message: str


class ChatResponse(BaseModel):
    reply: str


class TTSRequest(BaseModel):
    text: str
    voice: str = "zh-CN-XiaoxiaoNeural"


def limit_cn_chars(text: str, max_chars: int = 40) -> str:
    text = " ".join(text.split())
    return text if len(text) <= max_chars else text[:max_chars]


def call_deepseek(user_message: str) -> str:
    api_key = os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="缺少 DEEPSEEK_API_KEY 环境变量")

    url = "https://api.deepseek.com/chat/completions"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {
        "model": "deepseek-chat",
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
        "temperature": 0.4,
        "max_tokens": 80,
    }

    try:
        resp = HTTP.post(url, headers=headers, json=payload, timeout=30)
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"].strip()
    except requests.RequestException as exc:
        raise HTTPException(status_code=502, detail=f"DeepSeek 请求失败: {exc}") from exc
    except (KeyError, IndexError, TypeError) as exc:
        raise HTTPException(status_code=502, detail=f"DeepSeek 返回格式异常: {exc}") from exc


def call_zhipu(user_message: str) -> str:
    api_key = os.getenv("ZHIPUAI_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="缺少 ZHIPUAI_API_KEY 环境变量")

    url = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {
        "model": "glm-4-air",
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
        "temperature": 0.4,
        "max_tokens": 80,
    }

    try:
        resp = HTTP.post(url, headers=headers, json=payload, timeout=30)
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"].strip()
    except requests.RequestException as exc:
        raise HTTPException(status_code=502, detail=f"智谱请求失败: {exc}") from exc
    except (KeyError, IndexError, TypeError) as exc:
        raise HTTPException(status_code=502, detail=f"智谱返回格式异常: {exc}") from exc


@app.get("/", response_class=HTMLResponse)
def home() -> HTMLResponse:
    index_path = TEMPLATES_DIR / "index.html"
    with open(index_path, "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read(), media_type="text/html; charset=utf-8")


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    message = req.message.strip()
    if not message:
        raise HTTPException(status_code=400, detail="消息不能为空")
    reply = call_deepseek(message) if req.provider == "deepseek" else call_zhipu(message)
    return ChatResponse(reply=limit_cn_chars(reply, 40))


@app.get("/tts/voices")
def tts_voices() -> dict:
    return {
        "voices": [
            "zh-CN-XiaoxiaoNeural",
            "zh-CN-YunxiNeural",
            "zh-CN-XiaochenNeural",
            "zh-CN-XiaoyiNeural",
        ]
    }


@app.post("/tts")
async def tts(req: TTSRequest):
    try:
        import edge_tts

        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp:
            tmp_path = tmp.name

        communicator = edge_tts.Communicate(text=req.text, voice=req.voice)
        await communicator.save(tmp_path)
        return FileResponse(tmp_path, media_type="audio/mpeg", filename="reply.mp3")
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"TTS 生成失败: {exc}") from exc


STATIC_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=False)
