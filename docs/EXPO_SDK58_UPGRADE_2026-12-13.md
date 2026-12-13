# Expo SDK 58 iPhone preview

13 December 2026

The owner's iPhone 14 has Expo Go for SDK 58. The previous SDK 54 project was rejected before launch. This branch aligns the app with SDK 58, React Native 0.88.2, React 19.3 and the SDK's native module map. Node 24 is selected in `.nvmrc`.

## Behavior and scope

- Removed obsolete app config switches and the safe-area 5.6.2 patch. The new safe-area 5.11.1 package already uses safe element removal upstream.
- Updated the assistant's scroll reference to the strict React Native instance type. Initialized animation values and randomness lazily, subscribed to navigation focus as an external store, and synchronized profile drafts when their source changes. Account ownership is committed before pending care requests may update state.
- Kept scoped, documented lint exceptions for asynchronous session restoration and the layout-time clearing of a previous account's private chat.
- Repaired the notification workspace link when it points to another checkout. No UI redesign, robot movement command, hardware rewiring, backend deployment or release publication is included.

## Validation

- TypeScript: passed.
- ESLint with zero allowed warnings: passed.
- Mobile regression tests: all five test files passed, including reporting, device freshness, markdown and theme checks.
- Backend build: passed; all 45 existing backend tests passed. The HTTP tests required permission to bind their temporary local server.
- `expo install --check --npm`: dependencies up to date.
- Expo Doctor: 19 of 20 checks passed on two runs. The configuration-schema check could not resolve `exp.host` (`EAI_AGAIN`); this is an outstanding external validation limitation, not a schema result.
- Live iPhone manifest reports `58.0.0`; Metro served the iOS bundle successfully (HTTP 200, 1,623 modules). The development API proxy returned health status `ok`. The edge service rejects the default Python urllib identifier; the explicit `AdheronixPreviewCheck/1.0` identifier was accepted.

The preview is running on the laptop at `exp://192.168.0.6:8081`, with the existing hosted backend selected through `EXPO_PUBLIC_API_URL`. The phone must use the same reachable Wi-Fi. Physical iPhone sign-in, camera, sharing and other native behavior still require owner acceptance; successful bundling alone does not establish those results.

This branch is based on `3539908` (`codex/pi-phone-control`) and includes that branch's earlier hardware-control commits. A future PR must preserve and explain those dependencies or be rebased/cherry-picked onto an approved base. No merge approval is inferred from the request to run or upgrade the app.

References: [Expo upgrade guide](https://docs.expo.dev/workflow/upgrading-expo-sdk-walkthrough/), [SDK 58 release notes](https://expo.dev/changelog/sdk-58).

## Box screen follow-up

The owner reached the Box screen on the iPhone and reported a missing navigation object. The initial upgrade had missed two direct `@react-navigation/native` imports. SDK 58 no longer shares that external navigation context with Expo Router. The Box screen now uses `useIsFocused` from `expo-router`; the optional animation navigation context comes from `expo-router/react-navigation`. No extra navigation container is added.

Removed the three unused direct React Navigation dependencies and added an ESLint restriction on legacy navigation imports in application code. The motion hook now caches focus snapshots and reads `navigation.isFocused()` only during subscription/events, preserving the ambient fallback for companions outside a screen navigator. Regression checks cover initial subscription, focus/blur, unchanged snapshots and listener cleanup. All six mobile test files, TypeScript and zero-warning lint pass; the refreshed iPhone bundle and API proxy also pass. Physical Box screen reload remains the owner's final acceptance step.
