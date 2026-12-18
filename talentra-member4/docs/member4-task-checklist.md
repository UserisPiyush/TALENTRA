# Member 4 task checklist

## Backend
- [x] Gig worker profile and skills
- [x] Gig availability and overlap validation
- [x] Gig request creation/listing
- [x] Gig applications and employer review
- [x] Gig assignment and status lifecycle
- [x] Gig earning snapshot reconciliation
- [x] Consultant profiles and verification status field
- [x] Sourcing requests and consultant invitations
- [x] Invitation acceptance and candidate submission
- [x] Outreach log and submission review
- [x] Consultant commission calculation on hired submission
- [x] Licence plans and seat allocation/release
- [x] Device registration/listing/revocation
- [x] Subscription plans, checkout order and cancellation
- [x] Payment webhook mock and invoice creation
- [x] Wallet ledger, balance, credit and debit
- [x] Refund request and profile-download billing history
- [x] Notification inbox, preferences and notification enqueue
- [x] Community posts/comments/moderation
- [x] FAQ and support ticket lifecycle
- [x] Analytics events and KPI reports
- [x] External webhook intake, deduplication and sync checkpoints

## Frontend
- [x] Operations dashboard
- [x] Gig marketplace page
- [x] Consultant dashboard
- [x] Subscription and billing page
- [x] Licence/device page
- [x] Notification centre
- [x] Community and support page
- [x] Analytics reports page

## Integration / release work remaining
- [ ] Align shared auth/database import paths with Member 1's final code
- [ ] Reconcile duplicate table definitions with the canonical foundation migration
- [ ] Run migration against the team's PostgreSQL database
- [ ] Add end-to-end API tests using seeded test tenants/users
- [ ] Connect a real payment provider and verify signed webhooks
- [ ] Configure Celery/Redis delivery worker for notifications and integration events
- [ ] Add provider-specific messaging and gig fulfilment adapters
- [ ] Run tenant-isolation/security tests and production backup/restore test
