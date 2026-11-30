# V2.8 runtime and cutover status

The private repository Ting-YiLin/minibench-v28-private contains the V2.8 plaintext transport source. Its branch is main. The two workflows are private-live.yml and private-aux.yml. Use SCHEDULE_FINAL.txt and the contracts in spec/.

Cutover is BLOCKED_CONFIG until the scheduled Work environment can read and write the private repository, the Metaculus secret is configured, and in-flight writes are reconciled. The old public executor remains present during this integration window. The copy in archive/ records its configuration before cutover. Move the old workflow out of .github/workflows only in the cutover window. Preserve sealed history and the locked run_live_free.yaml. The state branch is read-only for V2.8 Work. Provider credentials are optional.

Private code publication does not establish live readiness. This release did not dispatch a forecast or provider workflow.
