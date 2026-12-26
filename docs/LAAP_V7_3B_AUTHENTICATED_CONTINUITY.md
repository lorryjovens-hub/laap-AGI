# LAAP V7.3b — authenticated continuity replication

The existing LAIP Node identity uses Ed25519 public keys in the form
ed25519:BASE64(raw32). The Python reference uses that encoding with the
cryptography library, signing exact domain-separated UTF-8 bytes. This is a
new protocol envelope, not a claim of LAIP record/issuer-signature compatibility.

A trusted operator pins the logical identity and root public key out of band.
The brain alone holds the root signing key. Each body has its own enrolled
key, proves possession of a short-lived single-use challenge, and obtains a
read-only session with a persistent epoch and bounded lifetime. Signed
pull requests carry sequence, expected hash, session, counter and nonce.
Root-signed incremental pages are validated and applied transactionally.
The replica has no Runtime, device grants, raw memory or plan-resume API.

The host must use TLS, authenticated enrollment, protected key storage,
trusted clocks and exclusive database ownership. This reference does not
implement network transport, key rotation/re-enrollment, distributed
consensus, TPM integration or actuator leases. Revocation prevents new
server responses; previously issued signed pages can remain valid until
their short expiry. A remote disconnected body cannot observe revocation
immediately. Database rollback detection requires a trusted external anchor
(sequence, hash), retained separately from the replica DB. Local database
integrity assumes trusted storage; not encrypted or hostile-owner resistant.
A body may reconnect and read metadata; moving action authority is expressly
out of scope. Never auto-resume plans or inject historical state into live
CognitiveBus. Root key and device keys must never be logged or shared.

Tests use real Ed25519 keys, independent SQLite files, challenge replay,
request replay, revocation, restart, signature rejection, atomic page
validation and external anchor rollback detection. No live network needed.


## Hardening
Challenges are root-signed. A session ticket binds the challenge nonce; the
replica consumes that nonce and persists a strictly increasing session epoch.
Signed nonempty pages are retained atomically with event rows; reopening a
replica revalidates root signatures and reconstructs the chain, checking the
event index exactly. Previously admitted history remains readable after
session expiry. Signed pages increase disk usage. A trusted external anchor
is still required to detect truncation of an otherwise valid signed prefix,
and root/database rollback and clock manipulation remain deployment concerns.
No actual action lease or LifeKey protected key storage is implemented.
