# Mobile - Estate Manager

This directory contains the React Native mobile application for Estate Manager.

## Stack

- **Framework**: React Native with Expo
- **Language**: TypeScript
- **State Management**: React Query + Zustand
- **Offline**: AsyncStorage
- **Navigation**: Expo Router

## Status

**Prototype / Scaffold Runtime** - The mobile workspace is configured for Expo-style development, but the currently verified runtime baseline for the monorepo is the Next.js frontend and the FastAPI backend.

## Structure

```
mobile/
├── src/
│   ├── screens/
│   │   ├── auth/
│   │   ├── dashboard/
│   │   ├── payments/
│   │   ├── profile/
│   │   └── settings/
│   ├── components/
│   │   └── ErrorBoundary.tsx
│   ├── navigation/
│   ├── services/
│   │   └── storage.ts
│   └── hooks/
├── app.json
├── package.json
├── tsconfig.json
├── .env.example
└── Dockerfile.dev
```

## Features

- **Member Portal** - View payments, contributions, profile
- **Payment Processing** - M-PESA integration for mobile payments
- **Push Notifications** - Payment reminders and announcements
- **Offline Support** - View cached data without connection
- **QR Code Scanner** - Visitor check-in and gate access

## Development

### Using Docker (Recommended)
```bash
docker-compose up mobile-dev
```

### Local Development
```bash
npm install
npm start
# or
npm run ios
# or
npm run android
```

### Environment Variables
Copy `.env.example` to `.env` and configure:
- `EXPO_PUBLIC_API_URL` - Backend API URL
- `EXPO_PUBLIC_API_VERSION` - API version (v1)