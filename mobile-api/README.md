# Adheronix mobile app

The patient app uses **Expo SDK 58**, React Native 0.88 and React 19.3. Use an Expo Go build that supports SDK 58 on your iPhone. Node 24 LTS is selected by the repository's `.nvmrc`; Node 22 must be at least 22.13.

## Run on a physical iPhone

Install dependencies from the repository root with `npm ci`. Then, from `mobile-api`, run:

```bash
EXPO_PUBLIC_API_URL=https://adheronix-api.diamondhardware.co npx expo start --go --lan --port 8081
```

Connect the iPhone and laptop to the same Wi-Fi, scan the terminal QR code with the iPhone Camera, and open it in Expo Go. If Expo Go requests a login, use the same Expo account in the app and CLI. Keep the development server running while using the preview.

The Metro development proxy forwards `/care-api` to the selected backend, keeping it reachable from physical devices. The existing `npm start`/`start:lan` scripts choose a **local** backend on port 3000 instead; use the explicit command above to preview against the hosted backend. Production builds require `EXPO_PUBLIC_API_URL` at build time. Push registration is skipped in Expo Go; native push delivery requires a development or standalone build.

## SDK 58 upgrade notes

- Native packages follow Expo's published SDK 58 dependency map. `newArchEnabled` and `android.edgeToEdgeEnabled` were removed because newer Expo versions no longer accept these configuration switches.
- The old safe-area 5.6.2 web cleanup patch is removed: safe-area 5.11.1 uses `element.remove()` upstream. The workspace notification link is repaired if it points to an older checkout.
- Type and iOS bundle checks do not establish on-device acceptance. Recheck sign-in, Today, medication entry, camera permission/QR import and sharing on the physical iPhone. Robot wheel movement remains a separate hardware acceptance item.

Validation from the repository root:

```bash
npm run test:ui --workspace=mobile-api
cd mobile-api
npx tsc --noEmit
npx eslint . --max-warnings=0
npx expo install --check --npm
npx expo-doctor
```

References: [Expo upgrade guide](https://docs.expo.dev/workflow/upgrading-expo-sdk-walkthrough/), [SDK 58 changes](https://expo.dev/changelog/sdk-58).
