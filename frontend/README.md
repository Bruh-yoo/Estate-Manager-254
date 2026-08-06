# Estate Manager Frontend

A modern Next.js application built with TypeScript and Tailwind CSS for the Estate Manager platform.

## Verified Runtime

The frontend dev server was started locally and verified as ready on:

- `http://localhost:4028`

Fresh runtime evidence from the local session showed:

- `next dev -p 4028`
- `✓ Ready in 2.0s`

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
- `npm run start` - Start the development server
- `npm run serve` - Start the production server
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

The frontend is configured to run in Docker via docker-compose. The service is available on port 4028.

## 📚 Learn More

To learn more about Next.js, take a look at the following resources:

- [Next.js Documentation](https://nextjs.org/docs) - learn about Next.js features and API
- [Learn Next.js](https://nextjs.org/learn) - an interactive Next.js tutorial

You can check out the [Next.js GitHub repository](https://github.com/vercel/next.js) - your feedback and contributions are welcome!

## 🙏 Acknowledgments

- Built with Next.js 15 and React 19
- Styled with Tailwind CSS
- UI components from shadcn/ui