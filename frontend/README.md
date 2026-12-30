# Estate Manager Frontend

A modern Next.js application built with TypeScript and Tailwind CSS for the Estate Manager platform.

## Push-preparation checks

On `rebuild/clean-env`, the full frontend Jest suite passed (59 tests), TypeScript type-check passed, Next.js production build passed, and full workspace ESLint passed. The running Compose frontend image was not rebuilt or restarted; verify its digest before claiming it contains this source.

## 🚀 Features

- **Next.js 16** - current server runtime verified locally
- **React 19** - latest React runtime for the current UI layer
- **Tailwind CSS** - utility-first CSS framework for rapid UI development
- **shadcn/ui** - reusable UI components
- **React Query + Zustand** - state management
- **Framer Motion** - animations

## 🛠️ Installation

1. Install dependencies:
  ```bash
  npm install
  ```

2. Start the development server:
  ```bash
  npm run dev
  ```

3. Open [http://localhost:4028](http://localhost:4028) with your browser to see the result.

## 📁 Project Structure

```
frontend/
├── public/             # Static assets
├── src/
│   ├── app/            # App router components
│   │   ├── (auth)/     # Authentication routes
│   │   ├── (dashboard)/ # Dashboard routes
│   │   ├── (admin)/    # Admin portal routes
│   │   ├── (board)/    # Board portal routes
│   │   └── api/        # API routes
│   ├── components/     # Reusable UI components
│   │   ├── ui/         # shadcn/ui components
│   │   ├── forms/      # Form components
│   │   └── layout/     # Layout components
│   ├── lib/            # Utilities and helpers
│   │   ├── api/        # API client
│   │   ├── auth/       # Authentication utilities
│   │   └── utils/      # General utilities
│   └── hooks/          # Custom React hooks
├── next.config.mjs     # Next.js configuration
├── package.json        # Project dependencies and scripts
├── tsconfig.json       # TypeScript configuration
├── tailwind.config.js  # Tailwind CSS configuration
└── postcss.config.js   # PostCSS configuration
```

## 🎨 Styling

This project uses Tailwind CSS for styling with the following features:
- Utility-first approach for rapid development
- Custom theme configuration with CSS variables
- Responsive design utilities
- PostCSS and Autoprefixer integration
- Dark mode support

## 📦 Available Scripts

- `npm run dev` - Start development server on port 4028
- `npm run build` - Build the application for production
- `npm run start` - Start the production server (requires `npm run build` first)
- `npm run serve` - Start the production server (alias of `npm run start`)
- `npm run lint` - Run ESLint to check code quality
- `npm run lint:fix` - Fix ESLint issues automatically
- `npm run format` - Format code with Prettier
- `npm run type-check` - Run TypeScript type checking

## 📱 Deployment

Build the application for production:

  ```bash
  npm run build
  ```

## 🏢 Portals

- **Member Portal** - View payments, contributions, profile
- **Admin Portal** - Full system management
- **Board Portal** - Governance and reporting
- **Security Portal** - Security operations

## 🐳 Docker

The frontend runs in Docker via docker-compose:

- **Image**: `estate-manager-254-frontend`, built from `frontend/Dockerfile`
  (multi-stage: deps → `npm run build` → runner on `node:20-alpine`).
- **Server**: `next start -p 4028` (production server, not dev mode).
- **Port mapping**: `127.0.0.1:4028:4028` in the local Compose configuration.
- **No volume mounts**: the production container intentionally runs the exact
  filesystem baked into the image. The previous `./frontend:/app` bind mount
  and `/app/.next` / `/app/node_modules` anonymous volumes were removed
  because the anonymous `.next` volume allowed stale build output to shadow
  a freshly built image (the container kept serving an old build after a
  rebuild). Do not reintroduce them.
- **Rebuild flow after source changes**:
  ```powershell
  docker compose -p estate-rebuild build frontend
  docker compose -p estate-rebuild up --pull always -d --force-recreate frontend
  ```
  No `--renew-anon-volumes` flag is needed anymore (no anonymous volumes exist).

## 📚 Learn More

To learn more about Next.js, take a look at the following resources:

- [Next.js Documentation](https://nextjs.org/docs) - learn about Next.js features and API
- [Learn Next.js](https://nextjs.org/learn) - an interactive Next.js tutorial

You can check out the [Next.js GitHub repository](https://github.com/vercel/next.js) - your feedback and contributions are welcome!

## 🙏 Acknowledgments

- Built with Next.js 16 and React 19
- Styled with Tailwind CSS
- UI components from shadcn/ui