# ReconX — 3D Cybersecurity SOC Dashboard

<div align="center">
  <img src="public/favicon.svg" width="80" alt="ReconX Logo" />
  <h1>ReconX</h1>
  <p>A premium, futuristic 3D cybersecurity operations dashboard</p>
</div>

## Overview

ReconX is a **Security Operations Center (SOC) frontend dashboard** built with React + Vite. It provides real-time network monitoring, vulnerability scanning, threat intelligence, and network topology visualization — designed for integration with the **ReconX Django REST Framework backend**.

## Tech Stack

| Technology | Purpose |
|---|---|
| React 18 | UI framework |
| Vite 5 | Build tool & dev server |
| Tailwind CSS v3 | Utility-first styling |
| React Three Fiber | 3D visualizations |
| Drei | R3F helpers (OrbitControls, etc.) |
| Three.js | 3D engine |
| Framer Motion | Animations & transitions |
| Recharts | Network activity charts |
| Lucide React | Icon system |
| React Router v6 | Client-side routing |
| Zustand | Lightweight state management |
| Axios | HTTP client |

## Getting Started

> **Requires**: Node.js 18+

```bash
# Navigate to the frontend directory
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

App runs at: **http://localhost:5173**

> **Login**: Any email + any password works with the mock API.

## Project Structure

```
frontend/src/
├── components/
│   ├── layout/        # Sidebar, Navbar, DashboardLayout
│   ├── dashboard/     # KPICard, ThreatGlobe, NetworkChart, RecentScans
│   ├── ui/            # Button, Modal, Drawer, Badge, GlassCard, StatusIndicator
│   └── (scans, findings, network, reports)
├── pages/
│   ├── Login.jsx      # Cinematic 3D login page
│   ├── Register.jsx   # Registration page
│   ├── Dashboard.jsx  # Main SOC overview
│   ├── Targets.jsx    # Target management
│   ├── Scans.jsx      # Scan config + live progress
│   ├── Findings.jsx   # Vulnerability table + detail drawer
│   ├── Network.jsx    # 3D network topology
│   ├── Reports.jsx    # Report management
│   ├── Activity.jsx   # SOC event timeline
│   └── Settings.jsx   # Profile, security, appearance
├── services/          # Mock API layer (swap with real API later)
│   ├── apiClient.js   # Axios instance with auth interceptors
│   ├── authService.js
│   ├── targetService.js
│   ├── scanService.js
│   ├── findingService.js
│   ├── reportService.js
│   └── mockData.js    # All mock data
├── store/
│   └── index.js       # Zustand stores (auth, UI)
├── three/
│   └── BackgroundScene.jsx  # Animated 3D particle background
└── hooks/
    └── useCountUp.js  # Animated number counter
```

## Connecting to Django Backend

1. Set `USE_MOCK = false` in `src/services/apiClient.js`
2. Update `VITE_API_URL` in `.env` or use the Vite proxy (already configured for `http://localhost:8000`)
3. The service layer is already structured around Django REST endpoints:

```
/api/auth/login/      /api/auth/register/
/api/targets/         /api/targets/:id/
/api/scans/           /api/scans/:id/
/api/findings/        /api/findings/:id/
/api/reports/
/api/dashboard/stats/ /api/dashboard/network/
```

## Features

- ✅ **3D Background Scene** — Animated particles, nodes, connection lines, wireframe globe
- ✅ **Cinematic Login** — 3D globe with orbit controls
- ✅ **SOC Dashboard** — KPI cards with count-up animations, interactive threat globe, network chart
- ✅ **Target Management** — Cards with risk indicators, add/delete, search & filter
- ✅ **Security Scans** — Config form, live progress with terminal output
- ✅ **Findings Table** — SOC-style with severity badges + sliding detail drawer
- ✅ **3D Network Map** — Interactive nodes with click panel
- ✅ **Reports** — Table + generate report modal
- ✅ **Activity Timeline** — SOC event log with icons
- ✅ **Settings** — Profile, Security (2FA, sessions), Appearance, Notifications
- ✅ **Glassmorphism** — Consistent glass panels across all components
- ✅ **Responsive** — Mobile-friendly layout
- ✅ **Protected Routes** — Auth-gated pages with React Router

## Design System

- **Background**: `#020617` with subtle cyan grid
- **Glass**: `backdrop-blur` + `bg-white/4` + `border-white/8`
- **Primary**: Cyan `#06b6d4`
- **Secondary**: Purple `#8b5cf6`
- **Font**: Inter (UI) + JetBrains Mono (terminal)
