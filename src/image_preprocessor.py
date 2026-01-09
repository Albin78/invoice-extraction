import cv2
import numpy as np

def detect_and_correct_rotation(image):
    """
    Detect if image is rotated/slanted and correct it.
    Uses edge detection and Hough transform to find dominant angles.
    """
    # Convert to grayscale if needed
    if len(image.shape) == 3:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    else:
        gray = image.copy()
    
    # Apply edge detection
    edges = cv2.Canny(gray, 50, 150, apertureSize=3)
    
    # Use Hough Line Transform to detect lines
    lines = cv2.HoughLinesP(edges, 1, np.pi/180, threshold=100, minLineLength=100, maxLineGap=10)
    
    if lines is not None and len(lines) > 0:
        # Calculate angles of detected lines
        angles = []
        for line in lines:
            x1, y1, x2, y2 = line[0]
            angle = np.degrees(np.arctan2(y2 - y1, x2 - x1))
            angles.append(angle)
        
        # Find the median angle (more robust than mean)
        median_angle = np.median(angles)
        
        # Normalize angle to [-45, 45] range
        # This handles both clockwise and counterclockwise rotations
        if median_angle < -45:
            median_angle = 90 + median_angle
        elif median_angle > 45:
            median_angle = median_angle - 90
        
        # Only rotate if angle is significant (> 0.5 degrees)
        if abs(median_angle) > 0.5:
            # Get image dimensions
            (h, w) = image.shape[:2]
            center = (w // 2, h // 2)
            
            # Calculate rotation matrix
            M = cv2.getRotationMatrix2D(center, median_angle, 1.0)
            
            # Calculate new bounding dimensions
            cos = np.abs(M[0, 0])
            sin = np.abs(M[0, 1])
            new_w = int((h * sin) + (w * cos))
            new_h = int((h * cos) + (w * sin))
            
            # Adjust rotation matrix for new dimensions
            M[0, 2] += (new_w / 2) - center[0]
            M[1, 2] += (new_h / 2) - center[1]
            
            # Perform rotation with white background
            rotated = cv2.warpAffine(image, M, (new_w, new_h), 
                                     flags=cv2.INTER_CUBIC, 
                                     borderMode=cv2.BORDER_CONSTANT, 
                                     borderValue=(255, 255, 255))
            
            return rotated
    
    # Return original if no rotation needed
    return image

def preprocess_for_ocr(image):
    """
    Optimized preprocessing for invoice images.
    Enhances text clarity while maintaining speed.
    Now includes rotation correction for slanted images.
    """
    # Step 1: Detect and correct rotation first
    image = detect_and_correct_rotation(image)
    
    # Convert to grayscale if needed
    if len(image.shape) == 3:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    else:
        gray = image
    
    # Apply slight Gaussian blur to reduce noise (small kernel for speed)
    blurred = cv2.GaussianBlur(gray, (3, 3), 0)
    
    # Adaptive thresholding for better text contrast
    # This helps OCR detect text more accurately and quickly
    enhanced = cv2.adaptiveThreshold(
        blurred,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        11,  # Block size
        2    # Constant subtracted from mean
    )
    
    # Convert back to BGR for PaddleOCR (it expects color images)
    result = cv2.cvtColor(enhanced, cv2.COLOR_GRAY2BGR)
    
    return result

def should_preprocess(image):
    """
    Determine if image needs preprocessing based on quality metrics.
    Skip preprocessing for already clear images to save time.
    """
    # Convert to grayscale for analysis
    if len(image.shape) == 3:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    else:
        gray = image
    
    # Calculate image variance (measure of contrast)
    variance = cv2.Laplacian(gray, cv2.CV_64F).var()
    
    # If variance is low, image might benefit from preprocessing
    # High variance = already good contrast
    return variance < 100  # Threshold for "needs enhancement"

