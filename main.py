import os
import time
import requests
import webbrowser
from fastapi import FastAPI, HTTPException, Body, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from dotenv import load_dotenv

# Load env variables
load_dotenv()

# ─── Credentials ───
GEMINI_API_KEY     = os.getenv("API_KEY", "")           # Gemini (enhance-prompt text only)
SILICONFLOW_API_KEY = os.getenv("SILICONFLOW_API_KEY", "") # SiliconFlow (image generation)

import sys

# Support PyInstaller path resolution for bundled static assets
if getattr(sys, 'frozen', False):
    BASE_DIR = sys._MEIPASS
    # Outputs should be saved in the directory where the executable lives
    EXECUTABLE_DIR = os.path.dirname(sys.executable)
    OUTPUTS_DIR = os.path.join(EXECUTABLE_DIR, "outputs")
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    OUTPUTS_DIR = os.path.join(BASE_DIR, "outputs")

# Ensure outputs directory exists
os.makedirs(OUTPUTS_DIR, exist_ok=True)

app = FastAPI(title="ImagineX Neural Vision API", version="1.0.0")

@app.on_event("startup")
async def startup_event():
    # Only open browser automatically in frozen mode (when running from the .exe)
    # to avoid opening browser tabs repeatedly during development hot-reloads
    if getattr(sys, 'frozen', False):
        try:
            webbrowser.open("http://127.0.0.1:8000")
            print("[startup] Automatically opened http://127.0.0.1:8000 in your web browser")
        except Exception as e:
            print(f"[startup] Failed to open browser: {e}")

# Mount outputs separately so it works in both dev and packaged exe
app.mount("/static/outputs", StaticFiles(directory=OUTPUTS_DIR), name="outputs_static")
app.mount("/static", StaticFiles(directory=BASE_DIR), name="static")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Serve frontend ───
@app.get("/")
async def serve_frontend():
    return FileResponse(os.path.join(BASE_DIR, "imaginex-platform.html"))

# --- Pydantic Models ---
class GeneratePayload(BaseModel):
    prompt: str
    negative_prompt: Optional[str] = ""
    style: Optional[str] = ""
    steps: Optional[int] = 20
    cfg_scale: Optional[float] = 7.5
    width: Optional[int] = 1024
    height: Optional[int] = 1024
    model: Optional[str] = ""

class ImagePayload(BaseModel):
    image_url: Optional[str] = None
    image_b64: Optional[str] = None
    count: Optional[int] = 1
    scale_factor: Optional[float] = 2.0

class EnhancePromptPayload(BaseModel):
    prompt: str

# ─── Helper: map resolution to Qwen-Image supported size ───
def get_image_size(width: int, height: int) -> str:
    ratio = width / height
    if ratio > 1.6:   return "1664x928"    # 16:9
    elif ratio > 1.4: return "1584x1056"   # 3:2
    elif ratio > 1.1: return "1472x1140"   # 4:3
    elif ratio < 0.63: return "928x1664"   # 9:16
    elif ratio < 0.75: return "1056x1584"  # 2:3
    elif ratio < 0.9:  return "1140x1472"  # 3:4
    else:              return "1328x1328"   # 1:1 (default)

# ─── API routes (/api/v1 prefix to match frontend) ───

@app.post("/api/v1/generate")
async def generate_image(payload: GeneratePayload, request: Request):
    if not SILICONFLOW_API_KEY:
        raise HTTPException(status_code=500, detail="SILICONFLOW_API_KEY is missing from .env")

    # Build rich prompt from user selections
    full_prompt = payload.prompt
    if payload.style:
        full_prompt += f", {payload.style} style"
    if payload.negative_prompt:
        full_prompt += f". Avoid: {payload.negative_prompt}"

    image_size = get_image_size(payload.width or 1024, payload.height or 1024)

    request_body = {
        "model": "Qwen/Qwen-Image",
        "prompt": full_prompt,
        "negative_prompt": payload.negative_prompt or "",
        "image_size": image_size,
        "num_inference_steps": min(max(payload.steps or 20, 1), 100),
        "guidance_scale": payload.cfg_scale or 7.5,
        "batch_size": 1,
    }

    headers = {
        "Authorization": f"Bearer {SILICONFLOW_API_KEY}",
        "Content-Type": "application/json",
    }

    print(f"[generate] SiliconFlow Qwen-Image | size={image_size} | prompt={full_prompt[:100]}")

    try:
        response = requests.post(
            "https://api.siliconflow.com/v1/images/generations",
            headers=headers,
            json=request_body,
            timeout=120
        )
    except requests.exceptions.Timeout:
        raise HTTPException(status_code=504, detail="Request timed out. Please try again.")

    if response.status_code != 200:
        print(f"[generate] SiliconFlow error {response.status_code}:", response.text)
        raise HTTPException(
            status_code=response.status_code,
            detail=f"SiliconFlow API error: {response.text}"
        )

    result = response.json()

    try:
        image_url = result["images"][0]["url"]
        seed = result.get("seed", int(time.time()))
    except (KeyError, IndexError) as e:
        print("[generate] Failed to parse response:", result)
        raise HTTPException(status_code=500, detail=f"Failed to parse image URL: {e}")

    print(f"[generate] [OK] Qwen-Image generated: {image_url[:80]}...")

    # Download the generated image and save it locally in the outputs directory
    local_image_url = image_url
    try:
        print(f"[generate] Downloading image from SiliconFlow CDN...")
        img_response = requests.get(image_url, timeout=30)
        if img_response.status_code == 200:
            content_type = img_response.headers.get("content-type", "")
            ext = "jpg" if "jpeg" in content_type.lower() else "png"
            filename = f"generation_{seed}_{int(time.time())}.{ext}"
            filepath = os.path.join(OUTPUTS_DIR, filename)
            with open(filepath, "wb") as f:
                f.write(img_response.content)
            # Use the local path for the frontend
            local_image_url = f"/static/outputs/{filename}"
            print(f"[generate] [OK] Image saved locally to {filepath}")
        else:
            print(f"[generate] [Warning] Failed to download image, status: {img_response.status_code}")
    except Exception as img_err:
        print(f"[generate] [Warning] Error downloading/saving image: {img_err}")

    return {
        "success": True,
        "image_url": local_image_url,
        "model_used": "Qwen/Qwen-Image (SiliconFlow)",
        "seed": seed,
        "parameters": payload.model_dump()
    }


@app.post("/api/v1/img2img")
async def img2img(payload: Dict[str, Any] = Body(...)):
    return {"success": True, "image_url": "https://images.unsplash.com/photo-1620641788421-7a1c342ea42e?q=80&w=1024&auto=format&fit=crop", "seed": 12345}

@app.post("/api/v1/inpaint")
async def inpaint(payload: Dict[str, Any] = Body(...)):
    return {"success": True, "image_url": "https://images.unsplash.com/photo-1620641788421-7a1c342ea42e?q=80&w=1024&auto=format&fit=crop", "seed": 12345}

@app.post("/api/v1/controlnet")
async def controlnet(payload: Dict[str, Any] = Body(...)):
    return {"success": True, "image_url": "https://images.unsplash.com/photo-1620641788421-7a1c342ea42e?q=80&w=1024&auto=format&fit=crop", "seed": 12345}

@app.post("/api/v1/upscale")
async def upscale(payload: ImagePayload):
    return {"success": True, "image_url": payload.image_url or payload.image_b64, "upscaled": True}

@app.post("/api/v1/variations")
async def variations(payload: ImagePayload):
    return {"success": True, "variations": [payload.image_url] * (payload.count or 1)}

@app.post("/api/v1/enhance-prompt")
async def enhance_prompt(payload: EnhancePromptPayload):
    if not GEMINI_API_KEY:
        enhanced = payload.prompt + ", 8k resolution, highly detailed, masterpiece, dramatic lighting, volumetric lighting."
        return {"status": "success", "enhanced_prompt": enhanced}

    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent"
    headers = {"Content-Type": "application/json", "x-goog-api-key": GEMINI_API_KEY}
    prompt_instruction = (
        f"Take the following short prompt and enhance it into a highly detailed, descriptive "
        f"photography/art prompt suitable for an advanced image generator. "
        f"Only return the enhanced prompt text, nothing else. The prompt is: '{payload.prompt}'"
    )
    data = {"contents": [{"parts": [{"text": prompt_instruction}]}]}

    try:
        response = requests.post(url, headers=headers, json=data, timeout=30)
        if response.status_code == 200:
            result = response.json()
            enhanced_text = result["candidates"][0]["content"]["parts"][0]["text"]
            enhanced_text = enhanced_text.strip().strip('"\'')
            return {"status": "success", "enhanced_prompt": enhanced_text}
    except Exception as e:
        print("Enhance prompt error:", e)

    # Fallback
    enhanced = payload.prompt + ", 8k resolution, highly detailed, masterpiece, trending on artstation, dramatic lighting."
    return {"status": "success", "enhanced_prompt": enhanced}


@app.get("/api/v1/models")
async def get_models():
    return ["Qwen-Image", "FLUX.1-schnell", "FLUX.1-dev", "FLUX-1.1-pro", "FLUX.2-pro", "FLUX.2-flex"]

@app.get("/api/v1/styles")
async def get_styles():
    return ["Photorealistic", "Anime", "Cinematic", "Digital Art", "Cyberpunk", "Fantasy", "Watercolor", "Oil Painting", "3D Render"]

@app.get("/api/v1/status")
async def get_status():
    return {"status": "online", "gpu_utilization": "42%", "queue_length": 0}

@app.get("/api/v1/history")
async def get_history():
    return []

@app.get("/api/v1/image/{id}")
async def get_image(id: str):
    return {"id": id, "url": ""}

@app.delete("/api/v1/image/{id}")
async def delete_image(id: str):
    return {"status": "deleted", "id": id}

@app.post("/api/v1/image/{id}/save")
async def save_image(id: str):
    return {"status": "saved", "id": id}

@app.get("/api/v1/stream/{jobId}")
async def stream_job(jobId: str):
    return {"status": "completed", "jobId": jobId}

if __name__ == "__main__":
    import uvicorn
    # If running inside PyInstaller, pass the app object directly and disable reload
    if getattr(sys, 'frozen', False):
        uvicorn.run(app, host="127.0.0.1", port=8000, reload=False)
    else:
        uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
