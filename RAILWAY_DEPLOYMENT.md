# KisanAI hosted deployment

The Docker image runs the FastAPI API and admin website on one HTTPS origin. Railway is the current target, but the same image can run on another Docker host with persistent storage.

## Railway configuration

- Repository root: the APP repository root containing Dockerfile and railway.toml.
- Attach a persistent volume at /kisan-data. Railway supplies RAILWAY_VOLUME_MOUNT_PATH when the volume is mounted.
- Use one service replica. The server starts one Uvicorn worker so the in-memory SSE notifications share one process.
- Use DATA_MODE=sample, DEMO_OPEN=true, APP_ENV=production, SMS_PROVIDER=none for initial demonstration.
- The server creates a mode-specific SQLite database and signing keys on the mounted volume. Docker builds cannot reset the database.
- Generate a Railway HTTPS public domain. Health check is /health; the dashboard is /admin/ on the very same domain.
- Enter the actual HTTPS origin in the existing mobile login screen Server URL dialog. Once tested, build the APK with --dart-define=KISANAI_API_URL=<verified HTTPS origin>.
- Do not use personal KYC details in the public demo. Real mode needs its own restricted deployment, real SMS credentials, staff provisioning, and payment configuration (live payments remain disabled).

## Verification checklist

1. Check /health returns HTTP 200, brand KisanAI, db_ready true, and data_mode sample.
2. Register a new dummy Farmer, Buyer and Delivery Partner from the Android app.
3. Confirm each registration appears in the admin Verification Centre with DEMO RECORD and Pending status.
4. Complete the role-specific officer approval and confirm the app refreshes its status.
5. Restart the service and confirm the same IDs and statuses are retained.
6. Review real-mode isolation and permissions before introducing real user records.

## Current limitation

The Railway account and GitHub repository must be connected to publish the latest code. A local direct-route test validated health, dashboard mount, three registrations, manual founder approvals, and an idempotent re-bootstrap against the same demo database. Docker image build, deployed HTTPS integration and actual Android-device testing remain outstanding.
