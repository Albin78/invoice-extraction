import os
import cv2
import numpy as np
from pdf2image import convert_from_path


def resize_image_if_needed(image, max_dim=1000):
    """
    Aggressively resizes image for maximum OCR speed.
    Maintains aspect ratio.
    """
    h, w = image.shape[:2]
    if max(h, w) > max_dim:
        scale = max_dim / max(h, w)
        new_w = int(w * scale)
        new_h = int(h * scale)
        # Use INTER_LINEAR for faster resizing (vs INTER_AREA)
        return cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_LINEAR)
    return image

def load_image_from_bytes(file_bytes):
    """
    Loads an image from bytes (e.g., from API upload).
    """
    nparr = np.frombuffer(file_bytes, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if img is None:
        return []
        
    return [resize_image_if_needed(img)]

def load_document(file_path):
    """
    Loads a document (PDF or Image) and returns a list of OpenCV images (numpy arrays).
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")

    ext = os.path.splitext(file_path)[1].lower()
    images = []

    if ext == '.pdf':
        try:
            pil_images = convert_from_path(file_path)
            for pil_img in pil_images:
                open_cv_image = np.array(pil_img)
                open_cv_image = open_cv_image[:, :, ::-1].copy() 
                images.append(resize_image_if_needed(open_cv_image))
        except Exception as e:
            print(f"Error converting PDF: {e}")
            print("Ensure Poppler is installed and in PATH.")
            return []
            
    elif ext in ['.jpg', '.jpeg', '.png', '.bmp', '.tiff']:
        img = cv2.imread(file_path)
        if img is not None:
            images.append(resize_image_if_needed(img))
        else:
            print(f"Failed to load image: {file_path}")
            
    else:
        print(f"Unsupported file format: {ext}")

    return images
