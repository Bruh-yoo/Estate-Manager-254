# Mobile workspace

The `mobile/` directory is an Expo/React Native workspace with TypeScript
configuration, an app manifest, a development Dockerfile, and a small set of
tracked source files. It is a prototype/scaffold; the member, payment,
notification, visitor, and offline user journeys are not verified as complete.

## Local development

Use the scripts declared in `package.json`:

```powershell
npm install
npm start
```

`npm run ios`, `npm run android`, and `npm run web` are also declared there.
The workspace has no tracked mobile test files; the presence of a `test` script
does not establish that the mobile app has been tested.

The API URL and version setting names are listed in `.env.example`. Supply
values only through approved local configuration. See the [root README](../README.md)
for current project status.
