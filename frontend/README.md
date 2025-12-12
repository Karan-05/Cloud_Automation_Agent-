# Cloud Console Manager - Frontend

Electron + Next.js desktop application for Cloud Console automation.

## Tech Stack

- **Electron 28+**: Desktop application framework
- **Next.js 14+**: React framework with App Router
- **TypeScript**: Type-safe development
- **Tailwind CSS**: Utility-first styling
- **Zustand**: State management
- **Socket.io**: Real-time communication with backend

## Project Structure

```
frontend/
├── main/                    # Electron main process
│   ├── index.ts            # Main entry point
│   ├── window.ts           # Window management
│   ├── browser-view.ts     # Embedded browser management
│   ├── backend-launcher.ts # Django backend launcher
│   ├── ipc-handlers.ts     # IPC communication
│   ├── preload.ts          # Preload script
│   └── utils/              # Utilities
│
├── renderer/               # Next.js renderer process
│   ├── app/               # Next.js App Router
│   ├── components/        # React components
│   ├── hooks/             # Custom React hooks
│   ├── stores/            # Zustand stores
│   ├── services/          # API & WebSocket clients
│   ├── types/             # TypeScript types
│   ├── lib/               # Utilities
│   └── styles/            # Global styles
│
├── public/                # Static assets
└── resources/             # Build resources
```

## Development

### Prerequisites

- Node.js 18+
- npm or yarn
- Python 3.11+ (for Django backend)

### Installation

```bash
# Install dependencies
npm install

# Start Next.js development server
npm run dev:next

# In another terminal, start Electron
npm run dev:electron
```

The application will:
1. Start the Django backend automatically
2. Load the Next.js renderer
3. Create the main window with embedded browser

### Development Workflow

1. **Frontend changes**: Edit files in `renderer/`, hot reload will work automatically
2. **Main process changes**: Edit files in `main/`, restart Electron
3. **Backend changes**: Backend will auto-reload via Django

## Building

### Development Build

```bash
npm run build
```

### Production Build

```bash
# Build for current platform
npm run electron:build

# Build for specific platform
npm run electron:build:mac
npm run electron:build:win
npm run electron:build:linux
```

## Architecture

### Electron Main Process

- **index.ts**: Application lifecycle, initialization
- **window.ts**: BrowserWindow creation and management
- **browser-view.ts**: Embeds Chrome browser for GCP Console
- **backend-launcher.ts**: Manages Django backend subprocess
- **ipc-handlers.ts**: Handles communication with renderer
- **preload.ts**: Secure bridge between main and renderer

### Renderer Process (Next.js)

#### State Management (Zustand)

- `agentStore`: Agent status, thinking, actions
- `chatStore`: Chat messages
- `taskStore`: Current task, history
- `sessionStore`: Session state, login status
- `uiStore`: Modal visibility, UI state

#### Services

- `api.ts`: REST API client for backend
- `websocket.ts`: Real-time updates via Socket.io
- `electron-bridge.ts`: Electron IPC wrapper

#### Key Components

- **Layout**: AppShell, Header, ControlBar
- **Browser**: BrowserContainer, TabBar (embedded browser)
- **Chat**: ChatPanel, MessageList, CommandInput
- **Controls**: PlayPauseButton, StatusIndicator
- **Modals**: LoginPrompt, ErrorModal, ConfirmDialog
- **History**: Task history with screenshots

## Features

### Embedded Browser

- Real Chrome browser embedded via Electron BrowserView
- Users can manually interact with GCP Console
- Agent can also control the browser

### Real-time Chat

- Natural language commands
- Live agent thinking/actions display
- WebSocket for instant updates

### Play/Pause Control

- Pause agent execution anytime
- Resume from where it stopped
- Manual intervention when needed

### Task History

- View all completed tasks
- Screenshot timeline
- Task details and logs

## Configuration

### Environment Variables

Create `.env.local`:

```
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_WS_URL=ws://localhost:8000
ELECTRON_START_URL=http://localhost:3000
```

### Build Configuration

Edit `electron-builder.yml` for build customization.

## Troubleshooting

### Backend Won't Start

- Ensure Django backend is set up in `../backend/`
- Check Python is installed: `python3 --version`
- Verify dependencies: `pip install -r requirements.txt`

### Browser View Not Showing

- Check main process logs in terminal
- Verify IPC communication is working
- Try restarting the application

### WebSocket Connection Failed

- Ensure backend is running on port 8000
- Check firewall settings
- Verify `NEXT_PUBLIC_WS_URL` in `.env.local`

## Security

- Context isolation enabled
- Node integration disabled in renderer
- Secure IPC bridge via preload script
- CSP headers configured

## Contributing

When adding new features:

1. Add types in `renderer/types/`
2. Create stores if needed in `renderer/stores/`
3. Implement services in `renderer/services/`
4. Build UI components in `renderer/components/`
5. Add hooks in `renderer/hooks/`

## License

See main project LICENSE file.
