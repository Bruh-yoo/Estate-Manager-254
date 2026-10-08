# Estate Manager Frontend

Next.js 16 frontend for the Estate Manager 254 platform.

## Technology Stack

- **Framework**: Next.js 16.2.10 (App Router)
- **React**: 19.0.3
- **Language**: TypeScript 5.x
- **Styling**: Tailwind CSS 3.4.x
- **Animations**: Framer Motion 12.x
- **Icons**: Lucide React 1.28.x
- **State Management**: Zustand 4.x
- **Data Fetching**: TanStack React Query 5.x
- **Forms**: React Hook Form 7.x + Zod
- **UI Components**: Radix UI primitives

## Project Structure

```
frontend/
├── src/
│   ├── app/                   # Next.js App Router
│   │   ├── (auth)/           # Auth pages (login, register)
│   │   ├── member-portal/    # Member dashboard
│   │   ├── admin-portal/     # Admin dashboard
│   │   ├── api/v1/           # API routes (if needed)
│   │   ├── layout.tsx        # Root layout
│   │   ├── globals.css       # Global styles + theme
│   │   └── providers.tsx     # Context providers
│   ├── components/
│   │   ├── ui/               # Shared UI components
│   │   ├── layout/           # Layout components
│   │   └── features/         # Feature-specific components
│   ├── lib/
│   │   ├── api/              # API client
│   │   ├── utils/            # Utility functions
│   │   └── config.ts         # App configuration
│   ├── store/                # Zustand stores
│   ├── types/                # TypeScript types
│   └── hooks/                # Custom React hooks
├── public/                   # Static assets
├── tailwind.config.js        # Tailwind configuration
├── next.config.*             # Next.js configuration
└── package.json
```

## Getting Started

### Prerequisites

- Node.js 20+
- npm or pnpm

### Installation

```bash
# Install dependencies
npm install

# Copy environment variables
cp .env.example .env.local
```

### Development

```bash
# Start development server on port 4028
npm run dev

# The app will be available at http://localhost:4028
```

## Docker

Build and run the frontend in Docker for a production-like flow:

```powershell
# Build a local image
docker build -t estate-manager-frontend .

# Run the container (exposes 4028)
docker run -p 4028:4028 estate-manager-frontend

# Or use Docker Compose to build and recreate services
docker compose build
docker compose up -d --force-recreate
docker compose ps
```

### Commands

| Command | Description |
|---------|-------------|
| `npm run dev` | Start development server |
| `npm run build` | Build for production |
| `npm run start` | Start production server |
| `npm run lint` | Run ESLint |
| `npm run lint:fix` | Fix ESLint errors |
| `npm run format` | Format with Prettier |
| `npm run type-check` | Run TypeScript compiler |
| `npm test` | Run tests |
| `npm run test:coverage` | Run tests with coverage |

### API Configuration

The frontend connects to the backend at `http://localhost:8000` by default.

Environment variables (see `.env.example`):

- `NEXT_PUBLIC_API_URL` - Backend API URL (default: http://localhost:8000)

Note: When running the frontend in Docker or with a non-default backend location, set `NEXT_PUBLIC_API_URL` accordingly before starting the dev server or in your Docker Compose environment.

## Theme

The application uses a "Dark Luminous Green" design system defined in `src/app/globals.css`.

Key CSS variables:
- `--bg-base`: Page background (#03120A)
- `--bg-surface`: Sidebar/header (#07200F)
- `--bg-card`: Cards/panels (#0B2A16)
- `--accent`: Primary action color (#39FF88)
- `--text-primary`: Primary text (#E8FFF1)

## Authentication

Authentication uses HttpOnly cookies set by the backend. The frontend uses a Zustand store (`store/authStore.ts`) to manage authentication state.

Key flows:
1. User logs in via `/sign-up-login-screen`
2. Backend sets HttpOnly `access_token` and `refresh_token` cookies
3. Frontend calls `/auth/me` to get user profile
4. Protected routes redirect to login if not authenticated

## Available Pages

### Member Portal
- `/member-portal` - Member dashboard
- `/contributions` - View contributions
- `/payments` - Payment history
- `/visitor-registration` - Register visitors
- `/profile` - User profile

### Admin Portal
- `/estate-manager-dashboard` - Admin dashboard
- `/members` - Member management
- `/properties` - Property management
- `/financial-management` - Finance dashboard
- `/reports` - Reports and analytics
- `/maintenance-work-orders` - Maintenance requests

### Auth Pages
- `/sign-up-login-screen` - Login and registration

## Testing

```bash
# Run all tests
npm test

# Run with coverage
npm run test:coverage

# Type checking
npm run type-check

# Linting
npm run lint
```

## Build

```bash
# Production build
npm run build

# The output is in .next/
```

## Docker

The frontend can be built and run in Docker:

```bash
# Build image
docker build -t estate-manager-frontend .

# Run container
docker run -p 4028:4028 estate-manager-frontend
```

Or use docker-compose (see repository root).

## Related Documentation

- [Backend README](../backend/README.md)
- [API Documentation](../docs/api.md)
- [Architecture Documentation](../docs/architecture.md)
- [Deployment Guide](../docs/deployment.md)