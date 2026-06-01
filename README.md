# ImagineX — Neural Vision Platform

An ultra-premium, high-performance web application designed for state-of-the-art text-to-image generation, custom style rendering, and automatic local image archival.

Developed under the visionary design of:
## **Author: TLILI SOULAYMEN**

![ImagineX Platform Interface](CAPTURE.png)

---

## ✦ Features & Technology Stack

ImagineX is built using a modern, efficient, and robust architecture to deliver a seamless user experience:

### 1. **Core Technologies**
* **Frontend**: Crafted using pure **HTML5** and **Vanilla CSS3** (leveraging modern styling tokens, custom ambient background grids, interactive glassmorphic panels, glowing neon triggers, and smooth micro-animations). 
* **Dual Theme Engine**: Features a seamless white/light theme alongside the standard premium dark/black theme. Your preference is persistently saved inside the browser's `localStorage` and animates with an exceptionally smooth, custom-timed CSS transition across all inputs, layout panels, and components.
* **Backend**: Powered by **Python 3.12** and **FastAPI** — an ultra-lightweight, high-performance web framework for robust API processing.
* **Server**: **Uvicorn** serves as the ASGI web server, enabling fast, asynchronous request handling and live code-reloading.

### 2. **AI Models & API Integration**
* **Image Generation Model**: **Qwen/Qwen-Image** (27-Billion parameters) hosted via the robust **SiliconFlow REST API**. This model is renowned for:
  * Exceptional detail and photorealism.
  * State-of-the-art **text rendering** capabilities inside generated images (e.g. signs, posters, typographic artwork).
  * High-quality style transfers across digital art, sketches, anime, oil paintings, and cinematic designs.
* **Prompt Enhancement Model**: **Google Gemini 2.0 Flash** (utilizing free tier text API). It takes a basic user prompt and automatically enriches it with professional photography descriptors, lighting specifications (e.g., volumetric, studio, golden hour), and artistic directions.

### 3. **Smart Local Storage Archival**
* The application automatically intercepts the temporary SiliconFlow CDN links, downloads the high-resolution generated images, and archives them locally inside a dedicated **`outputs/`** directory.
* Paths are dynamically served using absolute and relative mapping, resolving any potential browser loading issues or local CORS network discrepancies.

---

## ✦ How to Use the App (Step-by-Step)

### **Step 1: Configuration & API Keys**
Ensure your local environment file [`.env`](.env) is populated with your API credentials:
```env
API_KEY=your_gemini_api_key_here
SILICONFLOW_API_KEY=your_siliconflow_api_key_here
```

### **Step 2: Starting the Server**
Launch your terminal and navigate to the project directory:
```powershell
cd "path/to/cloned/repo"
.\venv\Scripts\python.exe -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```
*The server will initialize on **`http://127.0.0.1:8000`**.*

### **Step 3: Generating Images**
1. Open your browser and go to **`http://127.0.0.1:8000`**.
2. **Write a prompt**: Enter any description (e.g., *"A majestic elephant standing on top of a green hill"*).
3. **Optional (Enhance Prompt)**: Click the **✦ Enhance** button to let Gemini enrich the description with fine detail.
4. **Choose Presets**: Select a style preset (e.g., *Photorealistic*, *Cinematic*, *Anime*) and lighting (e.g., *Golden Hour*, *Neon*).
5. **Adjust Parameters**: Configure guidance (CFG), steps, and aspect ratio.
6. **Press Generate**: Watch the progress bar as the AI synthesizes the image.
7. **View and Save**: The image will appear on the workspace canvas. You can click **Save** to download it immediately, or retrieve it from your local **`outputs/`** folder!

---

## ✦ Built Executable Deployment (`txt2img.exe`)

The entire application—including all required packages, FastAPI backend, HTML platform frontend, and logo assets—has been fully compiled and packed into a **standalone single-click executable** located in your root directory:
👉 [**`txt2img.exe`**](txt2img.exe)

### How to Run the App using the Executable:
1. Double-click **`txt2img.exe`** in your file explorer.
2. A command window will open, launching the FastAPI server instantly.
3. Open **`http://127.0.0.1:8000`** in your browser to start generating!
4. Any generated images will be saved inside the **`outputs/`** directory created in the same folder where the `.exe` file is executed.

---

### How the Executable Was Built (For Developers):
The executable was compiled using **PyInstaller** with static asset bundling:
```powershell
# 1. Install PyInstaller in the virtual environment
.\\venv\\Scripts\\pip.exe install pyinstaller

# 2. Package the app as a single standalone executable, bundling HTML and Logo resources
.\\venv\\Scripts\\pyinstaller.exe --onefile --name txt2img --add-data "imaginex-platform.html;." --add-data "LOGO.png;." main.py

# 3. Copy the compiled executable from dist/ to your root workspace
copy dist\\txt2img.exe txt2img.exe
```

*Note: The code in `main.py` is configured with path resolution (using `sys._MEIPASS` when frozen) so that bundled assets load correctly in frozen environment, and generated images save to a physical folder on the user's hard drive.*
