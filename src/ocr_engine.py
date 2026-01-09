from paddleocr import PaddleOCR
from dotenv import load_dotenv
import os

load_dotenv()

class OCREngine:
    def __init__(self, lang='en'):
        # Heavily optimized PaddleOCR configuration for maximum speed
        self.ocr = PaddleOCR(
            use_angle_cls=False,  # Disable angle classification (30-40% faster)
            lang=lang,
            # Detection optimizations
            det_limit_side_len=960,  # Reduce from default 960 for faster detection
            det_db_thresh=0.3,       # Higher threshold = faster (default 0.3)
            det_db_box_thresh=0.5,   # Lower = faster box filtering (default 0.6)
            det_db_unclip_ratio=1.6, # Slightly higher for better text capture
            # Recognition optimizations  
            rec_batch_num=6,         # Batch processing for recognition
            # max_text_length=25,      # Limit text length for invoices
            # use_space_char=True,
            # drop_score=0.5          # Drop low confidence results early
        )

    def extract_text(self, img_array):
        """
        Runs OCR on an image array.
        Returns a list of detected text strings.
        """
        # PaddleOCR predict() returns a list of results.
        # With use_angle_cls=True (and newer versions), it often returns a structured dict in the list.
        result = self.ocr.ocr(img_array)

        # Extract text list based on the structure observed: result[0]['rec_texts']
        text_list = []
        
        if not result:
            return text_list

        # Case 1: Result is a list containing a dict (New structure)
        if isinstance(result, list) and len(result) > 0 and isinstance(result[0], dict):
            text_list = result[0].get('rec_texts', [])
        
        # Case 2: Result is a list of lines (Standard OCR output)
        elif isinstance(result[0], list):
            # flatten the list of lines
            # each line is [[points], [text, conf]]
            for line in result[0]:
                 if isinstance(line, list) and len(line) >= 2:
                     text_entry = line[1]
                     if isinstance(text_entry, tuple) or isinstance(text_entry, list):
                         text_list.append(text_entry[0])

        return text_list
