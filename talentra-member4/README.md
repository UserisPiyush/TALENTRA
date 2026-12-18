# Talentra — Member 4 Operations & Analytics Contribution

This package implements the Member 4 workstream from the Talentra specification: Gig Marketplace; Sourcing & Consultant Management; Licences & Devices; Subscriptions & Payments; Notifications & Community; Analytics & Reporting; and external integration boundaries.

## Important integration status

The two teammate ZIPs reviewed for this contribution contain directory scaffolds and `.gitkeep` files, not an existing runnable FastAPI application. This contribution therefore assumes the shared application will provide:

```python
# app/core/database.py
Base = declarative_base()
def get_db(): ...  # yields a SQLAlchemy Session

# app/core/dependencies.py
def get_current_user(): ...  # authenticated actor with id, organisation_id (or organization_id), roles
```

Do not overwrite Member 1's core files. If their final dependency names differ, change only the imports in the Member 4 routers. Mount the combined router from `app.modules.member4_shared.router` in `app/main.py`.

## Contents

- `backend/app/modules/gig`: worker profiles, availability, requests, applications, assignment and fulfilment status.
- `backend/app/modules/sourcing`: consultant profiles, sourcing requests, invitations, candidate submissions, outreach and review status.
- `backend/app/modules/licensing`: plans, seat allocation/release, device registration and revocation.
- `backend/app/modules/billing`: plans, checkout orders, payment webhook, subscriptions, wallet ledger, invoices, refunds and profile-download history.
- `backend/app/modules/comms`: notifications, preferences, community posts/comments/moderation, FAQs and support tickets.
- `backend/app/modules/analytics`: event capture, overview, recruitment funnel, revenue, gig and sourcing reports.
- `backend/app/modules/integration`: idempotent webhook intake and provider adapter interfaces.
- `frontend`: operations dashboard and typed API helper.
- `database/migrations/004_member4_operations.sql`: additive PostgreSQL migration.

## Integration

1. Merge the module folders into the same paths in the main repository.
2. Confirm Member 1 has `Base`, `get_db`, and `get_current_user` in the locations above. Align imports if needed.
3. Confirm core schemas/tables exist: `identity.user_account`, `organisation.organisation`, `jobs.job_requirement`, `profile.candidate_profile`, and `billing.subscription`.
4. **Do not run `004_member4_operations.sql` unchanged against the shared foundation.** Member 1's foundation already defines many gig, sourcing, billing, licensing, communications, analytics and integration tables. `CREATE TABLE IF NOT EXISTS` will silently leave the foundation's different column definitions in place.
5. Read `docs/FOUNDATION_INTEGRATION_REPORT.md`. Member 1's schema is canonical. Map Member 4 SQLAlchemy models to those tables and create a new additive migration containing only genuinely new extension tables/columns/indexes. The existing `004` file is retained as a draft/reference, not an approved production migration.
6. Mount router:

```python
from app.modules.member4_shared.router import router as member4_router
app.include_router(member4_router, prefix="/api/v1")
```

7. Configure frontend `VITE_API_BASE_URL` and pass the signed-in user's access token to `OperationsDashboard`.

## Run

Install the main app's requirements plus `requirements-member4.txt`, apply the SQL migration, start the existing FastAPI app, then visit `/docs` to inspect endpoints.

## Security and production notes

- Every organisation-owned query must be scoped to the authenticated organisation. The supplied endpoints do this for organisation-level gig, sourcing, billing and analytics data.
- The shared auth dependency must enforce tenant membership and role membership. Use a production-grade RBAC policy in Member 1's auth layer.
- Mock payment checkout/webhook is development-only. Replace it with a provider adapter (Razorpay/Stripe/etc.) and verify provider signatures against the raw body before changing payment state.
- Wallet entries are ledger events; do not update a stored balance directly. In production, make credits/debits and idempotency checks one transaction and add immutable-row triggers.
- Real notification delivery should be asynchronous (Celery/Redis) and respect notification preferences and consent.
- Do not send candidate PII to third-party messaging, payment, analytics or AI services unless consent and policy allow it.
- Device fingerprinting must be transparent and privacy-reviewed. Never use a raw device fingerprint as an authentication secret.
- Gig scheduling currently checks overlap in the service. Add a PostgreSQL exclusion constraint using `tstzrange` in the final integrated migration to close concurrent booking races.
- Sourcing candidate submission must be consent-based. Do not permit consultants to submit candidate personal data without a lawful basis and candidate notice/consent.
- Community content starts in `pending` moderation state; only approved public posts are returned.

## API groups

| Prefix | Purpose |
|---|---|
| `/api/v1/gig` | Worker profiles, availability, gig requests, applications, assignments |
| `/api/v1/sourcing` | Consultants, requests, invitations, submissions, outreach |
| `/api/v1/licensing` | Licence plans, seats, devices |
| `/api/v1/billing` | Plans, checkout, webhook, wallet, invoices, refunds, downloads |
| `/api/v1/comms` | Notifications, preferences, community, FAQ, support |
| `/api/v1/analytics` | Overview, recruitment funnel, revenue, gig/sourcing reports |
| `/api/v1/integrations` | External webhook intake |

See `docs/member4-implementation.md` for acceptance criteria and limitations.

## Apply migration and seed data

After the shared foundation schemas/tables exist:

```bash
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f database/migrations/004_member4_operations.sql
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f database/seeds/member4_seed.sql
```

The migration uses `btree_gist` for the active gig-assignment exclusion constraint. Your PostgreSQL role must be permitted to install that extension, or the DBA must install it first.

## Frontend pages included

- `OperationsDashboard.tsx` — operational summary.
- `GigMarketplacePage.tsx` — worker profile/availability, gig posting and applications.
- `ConsultantDashboard.tsx` — consultant profile, invitations and candidate submission.
- `BillingPage.tsx` — plans, checkout and invoice list.
- `LicensingDevicesPage.tsx` — device registration and revocation.
- `NotificationCenter.tsx` — inbox and mark-as-read.
- `CommunitySupportPage.tsx` — posts, FAQs and support tickets.
- `AnalyticsReportsPage.tsx` — recruitment, gig, sourcing and revenue reports.
- `OperationsNavigation.tsx` — operations navigation links.

Add these pages to the main React router; this contribution intentionally does not replace the shared application router or authentication context.
