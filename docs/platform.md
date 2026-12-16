# Platform notes

## Starting point

The original launcher calls cli.main, which shares training.Course with the loopback ThreadingHTTPServer. The browser uses hash routes, a static allowlist, an origin-checked JSON API and a same-origin standalone map. home.js owns the presentation helpers, practice.js owns the editor, and app.js owns routing. The illustrations, CSS variables and coach are reusable. The map builder parses the four syllabi. Its registry maps display numbers to durable slugs. The three Markdown directories are independent read-only inputs.

week supplies ordered tasks, workshops, hints, harnesses and recall prompts. The prompts have digest IDs. pace.py fits separate guided and workshop estimates. Grading runs GCC and fresh test processes under Bubblewrap and prlimit. The learner directory contains work/<exercise>/main.c and progress.sqlite3 in WAL mode. The old tables hold attempts including answer/result snapshots, help, reviews, warmups, notes, adjustments and map_marks. Map ratings are self-reports. Course days advance on passing submissions, while cards follow calendar dates.

The extension keeps those contracts. A normalised catalogue joins week and file-based content to the existing skill registry. An additive migration indexes historical attempts without rewriting them. Old definitions absent at migration time cannot be reconstructed. Independent practice uses its own versioned drafts so the shared CLI files stay intact. The optional interview controller has a separate outbound boundary.
