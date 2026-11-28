# Audiveris empty run-table patch

Base upstream commit: `7a36078e7ba0c006052c1f661b949cf9b729f505`.

This preserves the existing local RunTable change and its three regression cases. The original Audiveris worktree remains unchanged. Apply `git apply empty-run-table.patch` in a checkout of that commit, then copy `RunTableEmptyRoundTripTest.java` to `app/src/test/java/org/audiveris/omr/run/`.

Validation command: `gradlew.bat :app:test --tests org.audiveris.omr.run.RunTableEmptyRoundTripTest`. See `validation.json` for this baseline run. This patch is not part of the Python page-recognition default.

The copied Audiveris source change and test retain the upstream AGPL terms; see the included license.
