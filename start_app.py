import os
import subprocess
import sys
import webbrowser
import time
import signal

def main():
    print("Starting Unified Application Deployment...")
    
    base_dir = os.path.dirname(os.path.abspath(__file__))
    frontend_dir = os.path.join(base_dir, "frontend")
    backend_dir = os.path.join(base_dir, "backend")
    dist_dir = os.path.join(frontend_dir, "dist")
    
    # 1. Build Frontend if needed
    if not os.path.exists(dist_dir):
        print("Frontend build not found. Building now...")
        subprocess.check_call("npm.cmd install && npm.cmd run build", shell=True, cwd=frontend_dir)
    else:
        print("Frontend build found.")

    # 2. Start Backend Server
    print("Starting Backend Server...")
    # Set PORT=8000 explicitly
    env = os.environ.copy()
    env["PORT"] = "8000"
    
    server_process = subprocess.Popen(
        [sys.executable, "server.py"],
        cwd=backend_dir,
        env=env
    )
    
    print(f"Server PID: {server_process.pid}")
    
    # 3. Wait for server to start
    time.sleep(2)
    
    # 4. Open Browser
    url = "http://localhost:8000"
    print(f"Opening browser at {url}...")
    # webbrowser.open(url) # Let the user open it manually to avoid popup spam
    
    print("Application is running at http://localhost:8000")
    print("Press Ctrl+C to stop.")
    
    try:
        server_process.wait()
    except KeyboardInterrupt:
        print("\nStopping application...")
        server_process.terminate()
        server_process.wait()
        print("Stopped.")

if __name__ == "__main__":
    main()
