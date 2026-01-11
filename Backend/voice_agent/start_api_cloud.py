"""
Wrapper to start API server with LiveKit Cloud configuration
"""
import os
from dotenv import load_dotenv

# Force reload environment from .env file
load_dotenv(override=True)

# Explicitly set LiveKit Cloud variables to override any cached values
os.environ['LIVEKIT_URL'] = os.getenv('LIVEKIT_URL', 'wss://voice-1urwis4j.livekit.cloud')
os.environ['LIVEKIT_API_KEY'] = os.getenv('LIVEKIT_API_KEY', '')
os.environ['LIVEKIT_API_SECRET'] = os.getenv('LIVEKIT_API_SECRET', '')

print(f"Starting API server with LiveKit: {os.environ['LIVEKIT_URL']}")

# Now import and run the app
import uvicorn
from api_server import app

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8002, reload=False)
