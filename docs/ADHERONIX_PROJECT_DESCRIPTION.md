# Adheronix Project Description

Medication management and MediBox development

19 November 2026

Adheronix helps people organize prescribed medicines, follow a daily schedule, record what happened with each dose, and review that information before sharing it with someone involved in their care. The project combines a patient mobile app, a backend service and optional MediBox hardware. The app works without a connected box.

This document explains the project for team members, partners and other readers who need a complete product overview. It covers the patient experience, supporting technology, hardware development and the distinction between available software, experimental services and planned physical capabilities.

### The problem we address

A medication routine involves more than remembering a time. People also need to keep instructions together, understand which doses still need attention, record uncertainty honestly and explain practical difficulties such as running out of medicine. Adheronix brings these tasks into one place and gives patients a record they can use during a care conversation.

### Who the project serves

The patient is the main user. A clinician, pharmacist, family member or caregiver can receive a summary when the patient chooses to share it. Authorized administrators manage supporting records through backend tools. A dedicated clinician or caregiver portal is not part of the current patient app.

| Part of the project | Purpose |
| --- | --- |
| Patient app | Medication records, schedules, dose reporting, reminders, assistant and summaries. |
| Backend service | Accounts, patient data, scheduling, notifications, AI requests and device telemetry. |
| Optional MediBox | Physical reminders and medicine-removal observations, with further hardware development in progress. |

### What the information means

A patient reporting a dose and a sensor detecting a weight change are different observations. Neither establishes that medication was swallowed. Adheronix supports organization and communication; its records and illustrations are not a diagnosis or a measure of clinical improvement.

## Accounts and medication planning

### Personal accounts and profile

Patients can create an account, sign in, complete their profile and sign out. The profile supports a name and optional age, conditions, allergies and emergency contact details. Patients can update their information and save a push reminder preference.

Saving an emergency contact keeps contact details in the profile. It does not grant that person access to the account or automatically send a message.

### A personal medication list

Patients can add medicines using the information on their prescription or label. A record contains the medicine name, prescribed dose, instructions, number of daily doses and a planning period. The medication list supports searching by name, reviewing details, editing a record, managing its times and removing a record with confirmation.

The app distinguishes records added by the patient from imported records. Changing or removing an app record does not change the treatment prescribed by a clinician.

### Schedules and daily times

The medication form supports one to 24 distinct daily times and a planning period of one to 90 days. Each dose time uses a 24-hour clock. The backend creates dated dose entries and related reminder records from the saved plan.

Schedule edits preserve recorded dose history while replacing future unconfirmed reminders. The app validates missing details, duplicate or invalid times and unsupported planning periods. If the medication record saves but schedule creation fails, it explains that the schedule still needs attention.

### Importing compatible medication QR data

The scanner reads compatible QR codes containing structured medication information and places the imported details into the medication form. The patient reviews and completes the information before saving. Manual entry remains available when camera permission is declined or the QR cannot be read.

This is a QR import flow, not general recognition of pill packaging, ordinary retail barcodes or handwritten prescriptions. A QR code does not prove who prescribed a medicine. Prescription-photo extraction exists separately in the experimental backend services described later.

### A typical planning journey

A patient signs in, adds the details from a prescription, chooses the daily times and saves the plan. Those scheduled doses then appear in Today. Later schedule changes update future reminders while retaining the doses already recorded.

## Daily dose reporting and reminders

### Today and the daily plan

Today brings scheduled medicines, dose times and current record status together. It shows upcoming doses, entries that need review, patient-reported taken doses, skipped entries and records whose source is unknown. Daily and weekly progress summarize the patient records.

### Recording what happened

The taken action remains a single tap. Patients can also record a skipped dose, use the reporting sheet to correct an entry and return an uncertain entry to an unsure state. Corrections are available from Today and the seven-day history. Unsure remains unknown rather than becoming a taken dose.

When reporting a skipped dose, a patient may choose a reason and add a personal note. The choices include forgetting, running out, cost or access difficulties, concerns or side effects, a changed routine, difficulty taking the medicine and preferring not to say. Reasons are optional, and the personal note field allows up to 1,000 characters.

Brief supporting text can direct the patient toward a pharmacy or care team for relevant concerns. Recording a reason does not automatically contact anyone, make a referral or change a prescription. Editing an entry updates the current record; it is not an immutable history of every edit.

### Seven-day reporting rules

The reporting period follows the existing Africa Kigali schedule timezone. Summaries distinguish patient-reported taken doses, skipped and missed records, unanswered or unsure entries, and older taken records whose source is unknown.

The reported-taken percentage uses patient-reported taken entries divided by doses due or already recorded in the period. Upcoming unreported doses are excluded. When no doses qualify, the app displays a dash. This percentage describes the records, not verified ingestion or health improvement.

### Notifications and reminder preferences

The backend maintains medication reminder records and an in-app inbox. Patients can see unread notifications and mark individual items or all items as read. Notification data records channel outcomes so creating an inbox item is not confused with successful delivery through another channel.

Native push support includes account preferences, device token registration and permission handling. Actual delivery depends on native permissions and service configuration and still requires device acceptance testing. Email reminders are not available in the current setup. The app is not a guaranteed emergency alert or background alarm service.

## Care assistant summaries and experience

### A focused care assistant

The assistant supports questions about medication routines, general health education, preparing for appointments, understanding patient-entered records and using Adheronix or MediBox. It is designed to keep replies within this care scope and redirect unrelated requests.

Medication context is off by default. A patient can opt to include their records for a conversation. AI replies come through a configured external model provider; including context allows the backend to send relevant patient information with that request. The assistant is instructed not to diagnose, change prescriptions or recommend individualized dosing changes.

Replies support readable headings, emphasis, lists, code formatting and safe web links. Conversation state remains available while moving between app tabs during the running session. Conversations are not saved across app restarts. AI availability depends on the configured provider and network connection.

### Reviewing and sharing a care summary

The summary screen combines the medication list with seven-day dose history and the source-aware counts described earlier. Patients can review individual entries and correct them from the history.

The Share summary action opens a preview before using the phone sharing options. The web development preview can copy the text to the clipboard. The summary includes its date range, medication details, dose records and personal notes. Patients review the content and choose where to share it; the app does not automatically send it to a clinician or caregiver.

### A consistent patient experience

The app uses the accepted blue, aqua and mint palette across sign-in, onboarding, Today, medication management, the assistant, MediBox, inbox, profile and summaries. Shared navigation stays accessible through forms and supporting screens.

Lightweight illustrated companions represent daily care, conversation, the MediBox and the journal. Their expressions respond to recorded patient confirmations, while MediBox lighting follows recent device signals. Labels and icons accompany color. These expressions provide supportive feedback rather than a medical assessment.

The interface adapts to phone and wider preview layouts. Connection animation respects reduced-motion preferences and app background state. These design measures improve usability but do not constitute a complete accessibility certification.

## MediBox observations and app integration

### An optional physical companion

MediBox is the hardware part of Adheronix. Its intended role is to bring reminders and observations closer to the physical medicine container while keeping the patient app useful on its own. Devices are linked to patient accounts through backend provisioning; the current app displays linked devices rather than offering a complete consumer pairing wizard.

### What the MediBox screen shows

For a linked box, the app can display the latest weight, an estimated pill count, the time last seen and the latest device activity. The pill count is labeled as an estimate. A removal event is labeled as an observation rather than an intake confirmation.

Connection status uses the freshness of a valid reading. A signal within the previous two minutes produces the connected state. Older readings show an offline state, while a device without a valid reading waits for its first signal. The focused screen refreshes data every 15 seconds and checks signal freshness every five seconds.

### The ESP32 development prototype

The existing firmware prototype uses an ESP32-S3, an HX711 weight interface and a load cell, together with a display and reminder components. It retrieves a device schedule, measures weight, identifies sufficiently large weight drops, estimates inventory and queues removal observations for upload. Controls support checking status, syncing, muting and taring an empty container.

The backend accepts authenticated device weight and activity reports and exposes the patient-owned readings to the app. A device event does not silently confirm a dose, create a prescription, change an unrelated schedule or increase a health score.

### What has been demonstrated

The ESP32 project compiles and runs in Wokwi. Simulated weight changes produced a queued removal observation. Separate HTTP checks exercised schedule retrieval and telemetry recording while confirming that patient dose status stayed unchanged. Full delivery from the running simulator through to the app has not been established because the simulator gateway failed during integration attempts.

### Measurement and delivery limits

A single weight sensor cannot identify which medicine left a mixed compartment or prove swallowing. Demo weights and thresholds are not calibration for real tablets. Physical weighing, noise, drift, container handling and small-pill sensitivity still need testing. The prototype event queue is held in memory; durable event storage, robust duplicate handling and production device provisioning need further work.

## Physical MediBox and movement development

### The newer physical development direction

Physical development also includes a Raspberry Pi based MediBox concept and printable enclosure work. This is separate from the existing ESP32 simulator implementation. The intended capabilities include reminders, medicine-removal observations, explicit patient confirmation, app connectivity and controlled movement. A completed Pi implementation of these functions has not been demonstrated.

### Owner-reported components

The available inventory includes a Raspberry Pi 5 with 16 GB RAM, a microSD card and camera; a repaired four-wire load cell and HX711; an LCD1602; a buzzer, tactile button, red and blue LEDs; and ultrasonic sensors. Two working 6 V TT motors and compatible wheels are intended for drive. A third assembly has a faulty motor but a wheel that turns freely by hand.

A suitable motor driver and separate motor battery supply are planned but not yet confirmed available. An emergency motor-power cutoff is still needed. Sensor capacity, many component dimensions, power capability, cooling and mounting fit remain to be established.

### Printable base and medicine tray

The latest base request uses a 260 by 210 mm footprint as one connected printed part, with larger adjustable spaces for the existing TT drive components. The design retains the raised Raspberry Pi support and excludes a breadboard. Related CAD work includes a suspended load-cell stand and medicine tray.

The broader enclosure concept reserves room for electronics, separate motor power, a front display, sensors, indicators, a button, wiring and maintenance access. Earlier full-cover designs use different footprints and are not an approved matching cover for the latest base. Printed fit and the repaired sensor must be checked against the actual components.

### Movement and camera scope

The rear wheel arrangement is experimental and replaceable. Free hand rotation of a fixed TT wheel does not establish loaded turning, stability or safe powered movement. Obstacle sensing, motor control and movement behavior remain development targets rather than available autonomous navigation.

A camera is available in the physical inventory. Recognition of medication-taking actions was explored and then deferred. The project does not currently verify ingestion through video, recognize medicines in a mixed tray or provide an operating camera surveillance workflow.

## Platform administration and experimental services

### How the software fits together

The patient interface uses Expo and React Native with TypeScript and Expo Router. The backend uses NestJS and TypeORM with PostgreSQL. The app calls authenticated APIs for profile details, medicines, schedules, dose updates, notifications, assistant replies and patient-owned MediBox data.

The main stored records include patients, medication details, dated schedules, report status and notes, confirmation source, notifications, device weights and device events. Additional source modules maintain score records and optional AI knowledge data. PostgreSQL transactions coordinate schedule and reminder creation.

### Access controls and deployment

The backend uses token-based authentication, role checks, request validation and ownership checks on patient-scoped resources. Native session storage uses Expo SecureStore; the web development preview uses browser local storage. Device write routes use device credentials, while the app reads devices associated with the signed-in patient.

Deployment configuration packages the API and database as a separate Docker Compose application, with an HTTPS route to the API and an unexposed database. Database migrations, readiness checks and Android build and signing scripts support delivery. These controls are engineering measures, not a declaration of regulatory certification or completed security assessment.

### Administration

Role-restricted backend endpoints allow administrators to list and inspect patient and medication records, remove records and create patient notifications or broadcast notifications. Initial admin setup is protected by a setup key. These are API capabilities rather than a complete graphical administration product.

### Additional services in the source

The codebase contains an experimental event router and AI services for prescription-photo extraction, medication-interaction reasoning, knowledge retrieval, refill-related actions and language routing for English, French and Kinyarwanda. A health credit score module stores score changes, streaks and trends. These services are distinct from the standard care chat and are not a validated clinical decision system, dispensing service or pharmacy integration.

An optional background monitor is designed to review overdue or repeated missed records and request AI evaluation. It is disabled unless explicitly enabled in configuration. Contact and emergency webhook actions require configuration; without it, the code can store a patient notification or review flag. A stored review flag does not mean a clinician received a referral, and a webhook does not establish a completed emergency response.

Knowledge retrieval requires its database extension and data. Language quality, interaction reasoning, OCR accuracy, refill workflows and external escalation need separate verification before being presented as dependable patient services.

## Delivery status and project scope

Adheronix has a released Android app and deployed backend, alongside continuing software and hardware development. The following status distinguishes delivered work from capabilities that still need deployment, integration or physical validation.

| Area | Status described on 19 November 2026 |
| --- | --- |
| Android release | v1.0.1 published. It adds optional skipped-dose reasons, corrections and clearer summaries. |
| Phone acceptance | The owner reported successful use of v1.0.0. Physical-phone acceptance of v1.0.1 remains outstanding. |
| Backend reporting changes | Additional provenance and reporting changes exist in the software feature branch and have not been deployed. The new app supports the existing API. |
| Other platforms | iOS source/export and a web development preview exist. An iOS distribution release is not established. |
| Notifications | In-app inbox available. Native push needs device acceptance. Email is not configured. |
| MediBox | App and API telemetry paths exist. Complete simulator delivery and real hardware operation remain unverified. |
| Pi and moving base | Components and CAD development are in progress. Physical fit, weighing and powered movement need testing. |
| Advanced AI services | Experimental or configuration-dependent source capabilities; clinical reliability is not established. |

### A complete patient workflow

A patient creates an account, records their prescribed medicines and sets dose times. They use Today to report doses and note difficulties, ask the assistant a care question when useful, and review the seven-day summary before choosing whether to share it. If a MediBox is linked, its observations appear separately and do not replace the patient report.

### Validation and remaining work

Recorded software checks include backend and mobile tests, isolated PostgreSQL integration tests, TypeScript and lint checks, browser checks and Android build and signing verification. These establish specific engineering behavior, not clinical effectiveness. Physical sensor calibration, native notification acceptance, hardware integration and evidence that the overall product helps its intended users remain separate work.

### Project references

The detailed project records include Patient Experience, Patient Dose Reporting dated 18 November 2026, Release Notes for v1.0.1, the SmartBox Wokwi v2 README, and the owner-confirmed hardware inventory dated 19 November 2026. The medication, schedule, notification, AI, administration and SmartBox source modules define the underlying API behavior.
