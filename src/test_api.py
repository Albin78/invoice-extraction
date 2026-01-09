import requests
import time

# API endpoint
API_URL = "http://localhost:8000/extract"

def test_valid_image():
    """Test with a valid invoice image"""
    print("\n=== Testing with valid image ===")
    with open("test_img/inv_3.png", "rb") as f:
        start = time.time()
        response = requests.post(API_URL, files={"file": f})
        duration = time.time() - start
        
    print(f"Status Code: {response.status_code}")
    print(f"Response Time: {duration:.2f}s")
    print(f"Response: {response.json()}")

def test_unsupported_file():
    """Test with unsupported file format"""
    print("\n=== Testing with unsupported file (txt) ===")
    
    # Create a temporary text file
    with open("temp_test.txt", "w") as f:
        f.write("This is not an invoice")
    
    with open("temp_test.txt", "rb") as f:
        response = requests.post(API_URL, files={"file": ("test.txt", f)})
        
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")
    
    # Cleanup
    import os
    os.remove("temp_test.txt")

def test_health_check():
    """Test health check endpoint"""
    print("\n=== Testing health check ===")
    response = requests.get("http://localhost:8000/")
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")

if __name__ == "__main__":
    print("Starting API tests...")
    print("Make sure the API is running: uvicorn api:app --reload")
    
    try:
        test_health_check()
        test_valid_image()
        test_unsupported_file()
        print("\n✓ All tests completed!")
    except requests.exceptions.ConnectionError:
        print("\n✗ Error: Could not connect to API. Make sure it's running on http://localhost:8000")
    except FileNotFoundError as e:
        print(f"\n✗ Error: {e}")
        print("Make sure test_img/inv_3.png exists")
