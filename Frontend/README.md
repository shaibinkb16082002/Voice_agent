# Voice Agent Frontend

A modern React-based frontend for the LangGraph Multi-Agent Voice System.

## Features

- Real-time Chat Interface with AI agents
- Multi-Agent Support (HR, IT Support, Customer Care, Receptionist)
- Voice Input with Web Speech API
- Agent Visualization with emotions and specializations
- WebSocket Communication for real-time updates
- Agent Transfer Notifications
- Quick Actions for common queries
- Responsive Dark Theme with Tailwind CSS

## Tech Stack

- React 19 + Vite
- Tailwind CSS 4
- Lucide React Icons
- WebSocket API
- Web Speech API

## Installation

```bash
npm install
cp .env.example .env
npm run dev
```

Open `http://localhost:5173`

## Prerequisites

- Backend server running on `http://localhost:8000`
- Node.js 18+
- Modern browser with Web Speech API support

## Configuration

Edit `.env`:
```env
VITE_API_URL=http://localhost:8000
VITE_WS_URL=ws://localhost:8000
```

## Usage

**Text Chat**: Type and press Enter
**Voice Input**: Click microphone button to record
**Quick Actions**: Use pre-configured buttons for common queries
**Reset**: Click refresh button to start new conversation

## Building

```bash
npm run build
npm run preview
```

## Troubleshooting

- Ensure backend is running
- Grant microphone permissions
- Check browser console for errors
