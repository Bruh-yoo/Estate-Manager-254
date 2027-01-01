# Web frontend

The web application is a Next.js project in this directory. Its package
manifest is the source of truth for dependencies and commands.

## Local development

```powershell
npm install
npm run dev
```

The development server uses port `4028`.

## Available package scripts

| Command | Purpose |
|---|---|
| `npm run dev` | Start the Next.js development server |
| `npm run build` | Create a production build |
| `npm run start` | Serve a previously built application |
| `npm run lint` | Run ESLint |
| `npm run type-check` | Run the TypeScript compiler without emitting files |
| `npm test` | Run the Jest suite |
| `npm run test:coverage` | Run Jest with coverage |

The app router contains pages for sign-in, estate dashboards, members,
properties, finance, governance, security, visitors, communications, and
Excel workflows. A page's presence is not proof that its backend integration
or full user journey is complete.

No current test, coverage, or production-deployment result is asserted here.
See the [root README](../README.md) for database and import safety gates.
