"""
Quick Start Script for Voice Agent System

Starts the FastAPI backend server that serves the LangGraph multi-agent system.
The frontend (React) connects to this server via REST/WebSocket.

Usage:
    python start_server.py [port]

    Default port: 8000

Example:
    python start_server.py        # Starts on port 8000
    python start_server.py 8080   # Starts on port 8080
"""
import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def main():
    import uvicorn

    # Get port from command line or use default
    port = 8000
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            print(f"Invalid port: {sys.argv[1]}")
            sys.exit(1)

    print("=" * 60)
    print("  LANGGRAPH MULTI-AGENT VOICE SYSTEM - API SERVER")
    print("=" * 60)
    print()
    print("Backend starting on:")
    print(f"  REST API: http://localhost:{port}")
    print(f"  WebSocket: ws://localhost:{port}/ws/{{session_id}}")
    print()
    print("Available Agents:")
    print("  - Receptionist (entry point, routing)")
    print("  - HR Agent (leave, policies, payroll)")
    print("  - IT Support (tickets, VPN, technical)")
    print("  - Customer Care (inquiries, feedback)")
    print()
    print("API Endpoints:")
    print(f"  GET  http://localhost:{port}/agents")
    print(f"  POST http://localhost:{port}/chat")
    print(f"  GET  http://localhost:{port}/session/{{id}}")
    print(f"  GET  http://localhost:{port}/session/{{id}}/history")
    print(f"  POST http://localhost:{port}/session/{{id}}/reset")
    print(f"  WS   ws://localhost:{port}/ws/{{session_id}}")
    print()
    print("To start the frontend:")
    print("  cd ../Frontend")
    print("  npm install")
    print("  npm run dev")
    print()
    print("Press Ctrl+C to stop")
    print("=" * 60)
    print()

    # Start server
    uvicorn.run(
        "api_server:app",
        host="0.0.0.0",
        port=port,
        reload=True
    )


if __name__ == "__main__":
    main()
