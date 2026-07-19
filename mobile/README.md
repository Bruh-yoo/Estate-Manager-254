# Mobile - Estate Manager

This directory will contain the React Native mobile application for Estate Manager.

## Planned Stack

- **Framework**: React Native with Expo
- **Language**: TypeScript
- **State Management**: React Query
- **Offline**: AsyncStorage/Realm
- **Navigation**: React Navigation

## Status

**Not yet implemented** - This is a placeholder for the mobile application.

## Planned Structure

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
│   ├── navigation/
│   ├── services/
│   └── hooks/
├── app.json
├── package.json
└── tsconfig.json
```

## Features

- **Member Portal** - View payments, contributions, profile
- **Payment Processing** - M-PESA integration for mobile payments
- **Push Notifications** - Payment reminders and announcements
- **Offline Support** - View cached data without connection
- **QR Code Scanner** - Visitor check-in and gate access

## Development

Once implemented, run:
```bash
npm install
npm run ios
# or
npm run android