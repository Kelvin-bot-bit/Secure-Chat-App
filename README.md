# Cipher — Secure Chat

A full-stack, end-to-end-encrypted messaging application: React frontend, Flask backend, real-time delivery over Socket.IO, and hybrid RSA/AES encryption for messages, files, voice notes, and status posts.

<!-- Badges: uncomment and fill in once this repo is public / has CI configured
![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.10+-blue.svg)
![React](https://img.shields.io/badge/react-18-61dafb.svg)
-->

## Features

**Messaging**
- One-on-one and group chat with real-time delivery, typing indicators, and online/offline presence via Socket.IO
- Message edit, delete, reply, and emoji reactions
- Disappearing messages with a configurable per-message timer (auto-deleted for every participant, in real time)
- Client-side search within loaded message history
- Infinite-scroll pagination through chat history

**Encryption**
- Hybrid RSA-2048 (OAEP) + AES-256-GCM envelope encryption for every message
- RSA-PSS digital signatures — every message's authenticity is independently verifiable, not just its confidentiality
- Dual-envelope key wrapping so a sender can decrypt their own sent messages
- Per-member group encryption: every group member holds their own RSA-wrapped copy of the group's shared key
- Files, voice notes, and status posts follow the same wrapping scheme, scoped to whoever they're actually shared with

**Rich media**
- Encrypted file sharing with drag-and-drop upload, progress, and inline previews
- Voice messages — in-browser recording, waveform-style playback
- 1:1 audio/video calling over WebRTC, with Socket.IO used purely for signaling

**Social**
- Friend requests, blocking, and presence
- Groups with role-based membership (admin/member), invites, and management
- Status posts (24-hour expiring, friends-only, end-to-end encrypted) with per-post view tracking
- Real-time in-app notifications plus Web Push (VAPID) so notifications land even when the app isn't open
- Light/dark theme

**Admin**
- Role-gated admin dashboard: user management, audit log, live analytics (message/signup trends, login activity) rendered with Recharts

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | React 18, Vite, Tailwind CSS, React Router, Recharts |
| Backend | Flask, Flask-SocketIO (eventlet), SQLAlchemy, Flask-Migrate |
| Database | MySQL |
| Real-time | Socket.IO (chat, presence, typing, calls, notifications) |
| Encryption | `cryptography` (RSA-2048, AES-256-GCM, RSA-PSS) |
| Auth | JWT (httpOnly cookies) with CSRF double-submit protection |
| Push | Web Push / VAPID via `pywebpush` |
| Scheduling | APScheduler (disappearing-message and status cleanup) |

## Project structure

```
backend/
  app.py                  # Application factory, blueprint registration
  config.py                # Environment-driven configuration
  models/                  # SQLAlchemy models
  routes/                  # REST API blueprints
  services/                 # Business logic, encryption, cleanup jobs
  socket_events/            # Socket.IO event handlers (chat, presence, calls)
  migrations/               # Flask-Migrate schema history

frontend/
  src/
    components/            # UI components, grouped by feature
    context/                # Auth, Socket, Call, Notification, Theme providers
    pages/                  # Route-level pages
    lib/                    # API client, push notifications, socket setup
    utils/                  # Formatting and validation helpers
  public/
    sw.js                   # Service worker (Web Push only, no asset caching)
```

## Getting started

### Prerequisites

- Python 3.10+
- Node.js 18+
- MySQL 8+ (or another SQLAlchemy-supported database)

### Backend setup

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Create a `.env` file in `backend/`:

```env
FLASK_ENV=development
SECRET_KEY=change-me
JWT_SECRET_KEY=change-me

# Use 127.0.0.1 rather than localhost — avoids DNS-resolution issues
# under eventlet on some platforms.
DATABASE_URL=mysql+pymysql://root:yourpassword@127.0.0.1/secure_chat_app

# Web Push (optional — generate with `vapid --gen` after installing pywebpush)
VAPID_PUBLIC_KEY=
VAPID_PRIVATE_KEY=
VAPID_CLAIM_EMAIL=you@example.com
```

Set up the database:

```bash
flask db init        # first time only
flask db migrate -m "initial schema"
flask db upgrade
```

Run the server:

```bash
python app.py
```

### Frontend setup

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

The dev server proxies `/api` and `/socket.io` to the backend automatically (see `vite.config.js`), so no CORS configuration is needed locally.

## Security architecture

Every message is encrypted client-side-adjacent using a hybrid scheme:

1. A random AES-256 key is generated per message.
2. The message content is encrypted with AES-256-GCM.
3. The AES key is wrapped with the recipient's RSA-2048 public key (and, separately, the sender's own public key, so the sender can also decrypt their own sent messages).
4. The ciphertext is signed with the sender's RSA private key (RSA-PSS), so tampering or spoofing is independently detectable on decryption.

Group messages use a shared per-group AES key instead of a fresh key per message; every member holds their own RSA-wrapped copy of it, so adding or removing a member only requires re-wrapping that one key, not re-encrypting history.

**Known limitation:** private keys are decrypted server-side (from a user's password) at the moment a message is sent or read, rather than in the browser. This protects data at rest and in transit, and keeps a compromised database from being useful on its own — but it is not zero-knowledge end-to-end encryption in the strictest sense, since the server transiently handles plaintext. A fully client-side (Web Crypto API) key model is the natural next step for anyone extending this project toward that guarantee.

## Roadmap / not yet implemented

- Perfect forward secrecy (Signal-style Double Ratchet)
- Multi-device support (requires the client-side key model above)
- Group calling (current implementation is 1:1 only)
- TURN server configuration for callers behind restrictive NATs (STUN-only currently)
- Two-factor authentication (TOTP)

## License
This project is Created by Kelvin Kaiseyie 
