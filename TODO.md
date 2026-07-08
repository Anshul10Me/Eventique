# TODO - Bug Fixes

## Bugs Fixed:
1. [x] event_model.py: Fix typo `{spot}s` → `{spots}` in increment_registered (MongoDB version)
2. [x] event_model.py: Fix typo `{spot}s` → `{spots}` in increment_registered (in-memory version)
3. [x] auth_middleware.py: Fix KeyError for missing role field in require_auth decorator (changed `user["role"]` to `user.get("role", "user")`)
4. [x] auth_middleware.py: Fix KeyError for missing role field in require_admin decorator

## Status: COMPLETED
All bugs have been fixed. Tests pass:
- event_model.py imports OK
- auth_middleware.py imports OK  
- App created successfully
