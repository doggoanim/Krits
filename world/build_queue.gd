class_name BuildQueue
extends RefCounted
## Spreads a level's procedural building over several frames while it loads behind the
## loading screen. Builders that make their meshes in code (desert plants, town gates) hand
## their build to defer_or_run(): while Main is swapping a level in (`active`), the build waits
## here, and drain() runs the waiting builds a slice of milliseconds at a time, a frame apart,
## so the loading screen keeps drawing (its spinner turning) instead of freezing for the whole
## level at once. When nothing is loading, builds just run on the spot.

static var active := false
static var _jobs: Array[Callable] = []

## Runs `job` now, or queues it for drain() while a level is being swapped in.
static func defer_or_run(job: Callable) -> void:
	if active:
		_jobs.append(job)
	else:
		job.call()

static func pending() -> int:
	return _jobs.size()

## Runs every queued build, at most `budget_ms` of them per frame.
static func drain(tree: SceneTree, budget_ms := 16) -> void:
	while not _jobs.is_empty():
		var start := Time.get_ticks_msec()
		while not _jobs.is_empty() and Time.get_ticks_msec() - start < budget_ms:
			var job: Callable = _jobs.pop_front()
			if job.is_valid():
				job.call()
		await tree.process_frame
