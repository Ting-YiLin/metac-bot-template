# Rollback and cutover

Public pre-release parent is a65e44ee58a5578a1175d4a81f2069952f8a6faf. Revert the exact release commit listed in the deployment receipt with a new commit on the experiment branch. Preserve unrelated work and all historical files.

The existing public workflow remains in place pending coordinated cutover. Before cutover, reconcile in-flight runs and any unknown outcomes using official GET only. Isolate the legacy executor and update the same Work schedule 6b0d53d2bef88190944d16171d19e17d. Use the archived workflow as an audit reference. Restoring the former encrypted route after cutover requires a new user decision.

If the private executor fails after cutover, isolate its live trigger and preserve private queue, trace and receipt history. Continue research. Reconcile prior attempts through official GET. Never replay historical items. Fix forward and re-enable only one authorized executor.
