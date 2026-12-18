# Cross-member integration contract

## Required core contracts from Member 1
- `app.core.database.Base`
- `app.core.database.get_db`
- `app.core.dependencies.get_current_user`
- authenticated actor with `id`, `organisation_id` (or `organization_id`) and `roles`
- organisation membership validation in the authentication/dependency layer

## Required domain references from Members 2 and 3
- `identity.user_account(id)`
- `organisation.organisation(id)`
- `profile.candidate_profile(id)`
- `jobs.job_requirement(id)`
- `billing.subscription(id)` or the canonical subscription entity exposed by the billing foundation

## Events expected from other members for analytics

| Event | Producer | Meaning |
|---|---|---|
| `candidate_profile_completed` | Member 2 | Candidate completed profile |
| `resume_uploaded` | Member 2 | Resume version uploaded |
| `application_submitted` | Member 3 | Candidate applied to job |
| `application_reviewed` | Member 3 | Recruiter reviewed application |
| `candidate_shortlisted` | Member 3 | Candidate shortlisted |
| `interview_scheduled` | Member 3 | Interview scheduled |
| `offer_issued` | Member 3 | Offer issued |
| `candidate_hired` | Member 3 | Candidate hired |
| `decision_appealed` | Member 3 | Candidate submitted appeal |

Producers should call `/api/v1/analytics/events` or publish the same canonical event to the internal event bus. Do not have analytics query another module's private tables for every dashboard request in production.

## Shared database migration policy
Member 1 owns migration ordering and integration. Member 4 owns `004_member4_operations.sql` but must reconcile table overlaps with the shared baseline. Never rename or drop another module's table in this contribution. If the core migration already defines an entity, alter the existing table in a follow-up migration instead of creating a second source of truth.
