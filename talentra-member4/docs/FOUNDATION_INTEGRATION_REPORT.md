# Member 4 + Shared Foundation Integration Report

## Decision
Member 1's `001_initial_schema.sql` is the canonical database contract. Member 4 must extend it; it must not recreate baseline tables. The submitted Member 4 migration is **not safe to run unchanged** because it repeats multiple foundation tables with different columns and names.

## Confirmed overlaps

| Member 4 migration/model | Canonical foundation object | Required action |
|---|---|---|
| `billing.subscription_plan` | `billing.plan` | Use `billing.plan`; map amount/interval/features to foundation columns.
| `billing.wallet` | `billing.wallet` | Reuse foundation table; reconcile organisation ownership/currency.
| `billing.wallet_ledger` | `billing.wallet_ledger` | Reuse append-only ledger; do not create a second ledger.
| `billing.payment_order` | `billing.payment_order` | Reuse; align provider/idempotency fields.
| `billing.invoice` | `billing.invoice` | Reuse foundation invoice.
| `billing.refund` | `billing.refund` | Reuse foundation refund.
| `licensing.licence_plan` | `licensing.licence` | Use foundation licence and `billing.plan_entitlement`.
| `licensing.licence_seat` | `licensing.seat_allocation` | Reuse seat allocation.
| `licensing.registered_device` | `licensing.registered_device` | Reuse; compare fingerprint and revocation fields.
| `gig.gig_worker_profile` | `gig.gig_worker_profile` | Reuse; model columns must match canonical DDL.
| `gig.gig_availability` | `gig.gig_availability` | Reuse.
| `gig.gig_request` | `gig.gig_request` | Reuse.
| `gig.gig_application` | `gig.gig_application` | Reuse.
| `gig.gig_assignment` | `gig.gig_assignment` | Reuse.
| `sourcing.sourcing_request` | `sourcing.sourcing_request` | Reuse; consultant extension separate.
| `sourcing.consultant_request` | `sourcing.consultant_request` | Reuse.
| `sourcing.outreach_event` | `sourcing.outreach_batch` / `outreach_recipient` | Implement outreach against canonical batch/recipient model.
| `comms.notification` | `comms.notification` | Reuse.
| `comms.notification_preference` | `comms.notification_preference` | Reuse.
| `comms.community_post` | `comms.community_post` | Reuse.
| `comms.support_ticket` | `comms.support_ticket` | Reuse.

## New Member 4 extension candidates

- `sourcing.consultant_profile`
- `sourcing.sourcing_submission` (only if no equivalent candidate submission table exists)
- `licensing.licence_session` (only if identity session revocation does not cover this use case)
- `comms.community_comment` (if discussion threads are required)
- `analytics` aggregate/reporting views or materialized views
- `integration` provider-specific delivery/outbox tables, if not covered by existing `integration_event`

Before adding each extension, inspect the full DDL and add only genuinely missing fields/tables.

## Safe rollout sequence

1. Apply Member 1 migration to a disposable PostgreSQL database.
2. Compare `information_schema.columns` for every overlap against Member 4 SQLAlchemy models.
3. Change Member 4 models to map to the canonical schema; never rename/recreate core tables.
4. Create a new additive migration (e.g. `005_member4_extensions.sql`) containing only net-new tables, indexes and constraints.
5. Add tenant-scoped integration tests and run the migrations from an empty database.
6. Only then merge to `develop`.

## Critical correctness notes

- `CREATE TABLE IF NOT EXISTS` does not validate or reconcile an existing table's columns.
- Foundation `billing.plan` is the canonical plan table; a second plan catalogue would split subscription entitlements.
- Foundation `licensing.seat_allocation` is canonical; duplicate seat tables can bypass seat limits.
- Foundation wallet ledger is the financial source of truth. All balance changes must be transactional, idempotent and append-only.
- Payment webhooks must verify provider signatures before marking an order paid.
- All organisation-scoped reads/writes require tenant authorization, not just an `organisation_id` filter supplied by the client.
- Consultant candidate submissions require candidate notice/consent and duplicate-submission protection.
