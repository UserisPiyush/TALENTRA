# Member 4 implementation guide and acceptance criteria

## 1. Gig Marketplace

**Implemented flows:** worker profile upsert; worker availability creation with overlap detection; organisation creates and lists open gigs; worker applies once per gig; employer views applicants; employer assigns one applicant; worker assignment status progresses through `assigned`, `in_progress`, `completed`, `cancelled`, `disputed`; employer can reconcile an external earnings snapshot for completed work, and workers can list their assignments.

**Acceptance criteria:**
- A worker cannot create overlapping availability windows.
- A worker cannot apply twice to the same request.
- Only an organisation that owns a gig can list its applications or assign a worker.
- Assignment is rejected when the worker already has an overlapping active assignment.
- Every gig has a start/end window, budget, currency, pay type and lifecycle status.
- Actual gig fulfilment remains external; store its reference, not the provider's full execution data.

**Production hardening:** implement database exclusion constraint for concurrent assignments; add employer/worker cancellation rules, dispute evidence, milestone payments, ratings, payout reconciliation and worker verification workflow.

## 2. Sourcing and Consultant Management

**Implemented flows:** consultant profile; organisation creates a sourcing request linked to a job requirement; organisation invites a verified consultant; consultant accepts invitation in the shared workflow; invited consultant submits a candidate; consultant logs outreach; employer reviews a submission.

**Acceptance criteria:**
- Consultant must be verified and active before candidate submission.
- Consultant must be invited and have accepted before submitting against a request.
- Sourcing request is tenant-scoped to its owning organisation.
- Candidate submissions have explicit lifecycle status.
- Outreach records channel, message, status and timestamp.

**Integration requirement:** add an explicit `accept invitation` endpoint and candidate consent evidence before production. Candidate profile data is referenced by ID; do not duplicate sensitive resume contents into sourcing tables.

## 3. Licences and Devices

**Implemented flows:** active licence plan listing; transactional seat allocation; seat release; device registration; listing a user's devices; revoking a device and its sessions.

**Acceptance criteria:**
- Seat allocation requires an active organisation subscription.
- Allocation is organisation-scoped and checks the plan seat limit.
- A user/device fingerprint pair is unique.
- A revoked device cannot be used as an active device.
- Device revocation revokes sessions tied to that device.

**Production hardening:** derive device cap from the subscription's plan rather than a hard-coded default; enforce cap under a transaction/lock; create and validate sessions through Member 1's identity service; apply a partial unique index to active seats and use the final canonical `licensing.seat_allocation` name if that is the shared schema's chosen table.

## 4. Subscriptions and Payments

**Implemented flows:** plan listing; idempotent checkout order creation; subscription listing and cancellation; development-only mock webhook; subscription activation on successful payment; invoice creation; wallet creation, credit, debit and balance; refund request; paid profile-download recording and history.

**Acceptance criteria:**
- Amount and currency are server-derived from the selected plan, never trusted from the browser.
- Checkout has an idempotency key.
- Duplicate paid webhook does not create a second subscription/invoice.
- Wallet balance is computed from immutable ledger entries.
- Debit is rejected when funds are insufficient.
- Refund requests cannot exceed the original paid order amount.
- Payment card/bank details are never stored by Talentra.

**Production hardening:** provider signature verification, refund settlement webhook, tax calculation, invoice PDF generation, wallet ledger immutability trigger, transactional idempotency locking, proration, renewal/cancellation/dunning, payment reconciliation and gateway secret management. The current mock webhook is strictly local-development-only.

## 5. Notifications and Community

**Implemented flows:** user notification inbox; read/unread status; per-channel/per-event preferences; notification creation; public community posts/comments; moderation state; FAQ listing/creation; support tickets and support-agent status updates.

**Acceptance criteria:**
- Users can only read and mark their own notifications as read.
- Notification preference can suppress an event/channel combination.
- Community posts are pending moderation by default; only approved public posts are listed.
- Only moderation/support roles can moderate posts or update support tickets.
- Support tickets have priority and lifecycle state.

**Production hardening:** asynchronous email/SMS/push delivery, retry/dead-letter handling, template versioning, rate limits, abuse reporting, comment moderation, ticket assignment history and SLA metrics.

## 6. Analytics and Reporting

**Implemented reports:** event capture; organisation overview; recruitment funnel; paid revenue grouped by currency; gig request fill rate; sourcing requests/submissions/shortlisted/hired; subscription status counts.

**Acceptance criteria:**
- Organisation overview is scoped to the signed-in organisation.
- Reports expose the reporting period or source event definitions.
- Revenue is grouped by currency and is not incorrectly summed across currencies.
- Analytics events contain event name, entity reference, actor, organisation and timestamp.

**Production hardening:** scheduled aggregation into daily fact tables, timezone-aware date boundaries, event taxonomy/versioning, data retention, CSV export, dashboard caching, funnel conversion rates and role-based access to sensitive metrics.

## 7. External integrations

**Implemented boundary:** generic inbound webhook receipt, event ID/idempotency tracking, payload hash, status and provider adapter protocols for payments, notifications and gig fulfilment.

**Acceptance criteria:**
- Missing event IDs/signatures are rejected.
- Duplicate provider event is acknowledged without inserting a second event.
- Raw payload is hashed and processing is decoupled from HTTP acknowledgement.
- Provider-specific signature verification is mandatory before processing financial or personal-data-changing events.

**Production hardening:** verify HMAC/public-key signatures per provider; store encrypted raw payload only when required; use an outbox/inbox pattern; dispatch via Celery; add retries with exponential backoff; persist sync cursors; monitor provider health and reconciliation mismatches.

## 8. Definition of done

- Migration applied cleanly on a clean database and on a database with the shared core migration.
- API tests cover success, validation, forbidden access, not-found, duplicate/idempotency and tenant-isolation cases.
- OpenAPI docs list all Member 4 endpoints.
- Frontend dashboard handles loading, empty, error and populated states.
- No secrets or production personal data in Git.
- Main branch changes arrive only through reviewed PR to `develop`.
