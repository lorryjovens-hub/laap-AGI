# LAAP Identity Fabric and Research-to-Engineering V0.1

## Boundaries

Personal account, tenant, brain, device and memory revision are different identifiers.
Each personal account initially owns one tenant and one brain. Multiple device grants
route to the same canonical journal and existing authoritative memory catalog; no
new memory-content database or global Brain singleton is mounted. Enterprise
membership, team sharing, write/consolidation and data export/deletion are not
implemented. LAIP digital-life identity is distinct from civil identity.

China's National Network Identity Authentication Public Service rules:
https://www.cac.gov.cn/2025-05/23/c_1749711107835487.htm
Use only approved official integration, with voluntary consent and minimum
necessary data. Do not collect civil ID number, face data, or government raw
credentials. A provider-specific stable opaque subject, IF officially supplied
and permitted for this purpose, can be linked by the authenticated account owner.
If official service only verifies yes/no, use a separate attestation mechanism;
do not invent a persistent government identifier. No official API/SDK credentials
are present, and no live national provider is connected.

## Implementation

- csf_identity: allowlisted trusted verification adapter, one-use challenge,
  provider-verified recent authentication time, fresh session and explicit consent for linking, unique issuer/HMAC-subject
  binding, independent account/tenant/brain IDs; bearer sessions are hashed,
  scoped invitations are single-use, expire in <=600 seconds and require a fresh
  main-account session. Device tokens expire after 24 hours, stored as digests.
- csf_tenant_gateway: tenant is derived from verified credential, never user input;
  journal ownership and brain are checked; devices are bound to active epoch;
  CSF read and memory read have separate scopes. Revocation is checked again
  before returning data, but already delivered data cannot be recalled.
- research_pipeline: durable deduplication, assessment, implementation,
  observed Draft PR, exact-head required checks; no merge or shell execution.
  The reviewer and GitHub observers MUST be real trusted adapters. Fixture
  callbacks are not production proof. CI verification certifies observed checks
  on a specific SHA, not future commits or production deployment.

## Opt-in HTTP contract

POST /v1/identity/challenge {issuer,link,consent}
POST /v1/identity/complete {issuer,nonce,credential,link}
POST /v1/identity/logout (account bearer)
POST /v1/devices/invite {scopes} (fresh account bearer)
POST /v1/devices/redeem {enrollment_code}
GET  /v1/devices (account bearer)
POST /v1/devices/revoke {body_id} (fresh account bearer)
GET  /v1/csf/binding (device bearer, csf.read)
POST /v1/csf/read {epoch,after_seq,limit} (device bearer, csf.read)
POST /v1/memory/resolve {epoch,revision,reference} (device bearer, memory.read)

Only trusted host supplies IdentityAuthority(subject_key, providers) and
TenantAccess(journal_for, memory_lookup). journal_for(account) returns the ONE
canonical CsfJournal(account.account_id, account.brain_id) for that tenant;
memory_lookup must scope all SQL/vector/object/cache access by tenant and validate
record ACL. Bootstrap/provisioning of canonical tenant memory is host work.
Do not expose legacy Brain API or legacy device gateway alongside these endpoints
unless independently secured, and do not route tenant sessions to a global
integrator. Use HTTPS, secure token storage, rate limiting, request/credential
redaction, encrypted database and backup, KMS-managed durable subject key. Current
SQLite prototype has no built-in KMS, key rotation, account recovery, WebAuthn,
hardware attestation, refresh rotation or comprehensive audit/redaction.
Invitation possession is enrollment proof, not cryptographic device ownership.
Do not log response bodies. Pair only on an authenticated out-of-band channel.
Cross-process canonical journal ownership and external fencing remain deployment
requirements; re-enroll after epoch change. Auth operations must be protected by
a vetted IdP implementation (e.g. OIDC authorization code + PKCE with appropriate
issuer, audience, nonce, expiry/signature, auth_time/assurance and state validation, if supported).
Avoid custom token crypto and do not expose a fixture verifier to real traffic.

## Research pipeline

Daily automation: verified primary source and dates -> impact/risk/license review
-> smallest testable code slice -> independent research/ branch -> Draft PR
-> real CI observation at head SHA. ResearchPipeline is a reusable ledger, not
a scheduler or GitHub executor. Host must bind authenticated GitHub observer
callbacks and persist this ledger; scheduled ChatGPT task can still execute
the review/commit workflow through the connector without claiming the ledger
has been deployed. No automatic merge; no skipping CLA/security review; no
private code in public repositories. Research claims are not automatically
approved evidence, tests are not proof of research correctness.

## Acceptance

python -m unittest discover -s tests -p 'test_csf*.py'
python -m unittest discover -s tests -p 'test_research_pipeline.py'

Synthetic tests cover consent, unique linking, token/nonce expiry and replay,
revocation, tenant/epoch isolation, shared authoritative memory reference,
research dedupe, required exact-head CI and draft PR restrictions, and an aiohttp registration/read/revoke flow. No actual
national identity, hardware, live memory backend or production CI result claimed
until separately observed. No private data or secrets included in this PR.


## Official LAAP account bridge (opt-in)
The official D1 users table remains the account authority. `LAAPGrantProvider` in
`laap_brain/csf_laap_provider.py` validates a short-lived, one-use grant at the
fixed HTTPS issuer https://laap.cn, audience laap-agi, exact challenge nonce
and actual fresh authentication time. Server redemption key must be supplied
by the host from a dedicated secret store; do not pass it to browser, device,
frontend or log. Configure explicitly:
`providers={"https://laap.cn": LAAPGrantProvider(server_only_key)}`.
No redirects, bounded response, strict field set, no email-to-tenant inference.
The official opaque subject maps through the existing unique identity binding;
AGI account/tenant/brain IDs remain distinct. Device invite, scope and
revocation remain the existing authority. The accompanying official repository
draft documents and implements the feature-flagged grant API (laap--official
PR #6). Both must be reviewed and deployed together, with user consent UI,
rate limiting, genuine issuer and D1 verification, cross-service account
revocation, and actual client/physical device tests before enabling.
The new tests use a synthetic response at the fixed adapter boundary and
actual IdentityAuthority/SQLite; they do not prove production TLS or official
service availability. WeChat and national ID are not enabled.
