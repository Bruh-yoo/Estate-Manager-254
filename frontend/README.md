# Frontend - Estate Manager

This directory will contain the Next.js 15 frontend application for Estate Manager.

## Planned Stack

- **Framework**: Next.js 15 (React 19)
- **Language**: TypeScript
- **Styling**: Tailwind CSS
- **Components**: shadcn/ui
- **State Management**: React Query + Zustand
- **Animations**: Framer Motion

## Status

**Not yet implemented** - This is a placeholder for the frontend application.

## Planned Structure

```
frontend/
├── src/
│   ├── app/
│   │   ├── (auth)/
│   │   ├── (dashboard)/
│   │   ├── (admin)/
│   │   ├── (board)/
│   │   └── api/
│   ├── components/
│   │   ├── ui/
│   │   ├── forms/
│   │   └── layout/
│   ├── lib/
│   │   ├── api/
│   │   ├── auth/
│   │   └── utils/
│   └── hooks/
├── public/
├── package.json
└── tsconfig.json
```

## Portals

- **Member Portal** - View payments, contributions, profile
- **Admin Portal** - Full system management
- **Board Portal** - Governance and reporting
- **Security Portal** - Security operations

## Note on Docker Compose

The frontend service in `docker-compose.yml` is currently commented out. 
It will be re-enabled once the frontend application and Dockerfile are created.

## Development

Once implemented, run:
```bash
npm install
npm run dev