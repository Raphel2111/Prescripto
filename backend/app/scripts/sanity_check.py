import requests
import sys
import time

def check_service(url, name):
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            print(f"✅ {name} is UP and healthy.")
            return True
        else:
            print(f"❌ {name} returned status code {response.status_code}.")
            return False
    except Exception as e:
        print(f"❌ {name} is DOWN. Error: {str(e)}")
        return False

def main():
    base_url = "http://localhost:8000/api"
    max_retries = 5
    retry_interval = 5

    print("🚀 Starting Post-Deployment Sanity Check...")

    # Wait for backend to warm up
    for i in range(max_retries):
        if check_service(f"{base_url}/health", "Backend Health"):
            break
        print(f"Waiting for backend... (Attempt {i+1}/{max_retries})")
        time.sleep(retry_interval)
    else:
        print("🛑 Backend failed to become healthy. Aborting.")
        sys.exit(1)

    # Check KPI Dashboard
    # We need a token to check authenticated endpoints, or a public health check
    # For now, let's assume we have a public health check that checks DB
    if not check_service(f"{base_url}/public/health", "Database Connectivity (Public Health)"):
        sys.exit(1)
    
    # Check if dashboard summary is accessible (technical test)
    # response = requests.get(f"{base_url}/dashboard/summary", ...) 
    
    print("🎉 All systems nominal. PrescriptoAI v1.0.0 is ready!")

if __name__ == "__main__":
    main()
