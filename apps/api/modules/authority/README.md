# Module: authority

**Owns:** owner and representative grants, scope, validity, revocation.
**Phase:** MVP.

A submission binds a representative to one place. The owner signs in by SMS and approves in their own workspace. Requests expire after 48 hours, grants after 90 days. Either withdrawal or expiry invalidates review. The staff checks remain separate. SMS is off by default. The transactional outbox holds the destination, grant ID and version until delivery, expiry or account erasure. At every attempt the worker checks that the request is open, unexpired and bound to that phone, and that the representative is still active. It displays the original local deadline. Already handed-off SMS cannot be recalled. Drain existing invitation jobs before upgrading workers. Old jobs without a grant ID are dropped on upgrade and require resubmission if still needed.

Django app. Boundary: other modules use it only through `services.py` and its domain events, never its models. See `apps/api/README.md` and `docs/MASTER_PLAN.md` §6.
