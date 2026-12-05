# Held-out grading tests live in <case>/hidden/ and must not run when someone calls `pytest`
# by hand inside a case folder. The repair agent never sees this file: its sandbox copies only
# the case folder, and the grader copies hidden tests into the workspace root.
collect_ignore_glob = ["*/hidden/*"]
