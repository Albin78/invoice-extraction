from src.input_handler import load_document, load_image_from_bytes
from src.image_preprocessor import preprocess_for_ocr, should_preprocess, detect_and_correct_rotation
import time

def process_file_content(file_content, is_bytes, ocr_engine, extractor_engine):
    """
    Process file content (bytes or path) using provided engines.
    Includes smart preprocessing for optimal OCR performance.
    Now includes automatic rotation correction for slanted images.
    """
    start_time = time.time()
    
    # 1. Load Images
    if is_bytes:
        images = load_image_from_bytes(file_content)
    else:
        images = load_document(file_content)
        
    if not images:
        return {"error": "Failed to load document or empty file"}

    final_results = []
    
    # 2. Process each image
    for img in images:
        # Always apply rotation correction first (critical for slanted images)
        img = detect_and_correct_rotation(img)
        
        # Smart preprocessing: only preprocess if image quality is poor
        if should_preprocess(img):
            img = preprocess_for_ocr(img)
        
        # OCR
        text_list = ocr_engine.extract_text(img)
        
        # Extraction
        data = extractor_engine.extract(text_list)
        final_results.append(data)
        
    duration = time.time() - start_time
    
    return {
        "data": final_results
    }

