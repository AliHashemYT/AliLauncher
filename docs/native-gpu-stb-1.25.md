# GPU1.25 event polling

See artifacts/gpu-window-console-1.24-partial.json for the rejected full result and scoped successes. The issue was absent event polling in automatic fixtures, not a demonstrated device API failure. Java fixtures now poll after creation and once per frame; compiled call sites, loop edges and unchanged resource entries are checked locally. Actual target polling remains pending until a fresh1.25 console run passes its unchanged strict input gate. No physical input exercise is requested.
