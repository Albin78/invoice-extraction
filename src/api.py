from fastapi import FastAPI, UploadFile, File
from contextlib import asynccontextmanager
from fastapi.middleware.cors import CORSMiddleware
from src.ocr_engine import OCREngine
from src.extractor import FieldExtractor
from src.pipeline_service import process_file_content
import uvicorn

# Global variables to hold models
models = {}

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Load models on startup
    print("Loading OCR Engine... (This may take a few seconds)")
    models["ocr"] = OCREngine()
    print("Loading Extractor...")
    models["extractor"] = FieldExtractor()
    print("Models loaded successfully.")
    yield
    # Clean up (if needed)
    models.clear()

app = FastAPI(lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def health_check():
    return {"status": "ok", "message": "Invoice Extraction API is running"}

@app.post("/extract")
async def extract_invoice_data(file: UploadFile = File(...)):
    if not file:
        return {"error": "No file uploaded"}
    
    # Validate file type
    allowed_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.pdf'}
    file_ext = file.filename.split('.')[-1].lower() if '.' in file.filename else ''
    
    if f'.{file_ext}' not in allowed_extensions:
        return {
            "error": "Unsupported file format",
            "message": f"Only image files (JPG, PNG, BMP, TIFF) and PDF files are supported. Received: {file.filename}",
            "supported_formats": ["jpg", "jpeg", "png", "bmp", "tiff", "pdf"]
        }
        
    # Read file bytes
    content = await file.read()
    
    # Additional validation: check if content is not empty
    if not content:
        return {"error": "Empty file uploaded"}
    
    # Process using the pre-loaded models
    result = process_file_content(
        content, 
        is_bytes=True, 
        ocr_engine=models["ocr"], 
        extractor_engine=models["extractor"]
    )
    
    return result

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
