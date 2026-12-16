"""A practice budget, independent of progress locks and the recall calendar."""
from statistics import median

TARGET = 180
RESERVE = 30  # ten minutes each for recall, break and notes
FOCUS = TARGET - RESERVE
# Initial estimates for the whole guided set. Day 1 took the pilot learner
# roughly 10–12 minutes. Longer, blank-file implementations start on day 4.
GUIDED = (20, 30, 40, 50, 55, 65, 70)


def _factor(samples):
    """Shrink recent observations toward one, with more trust after several days."""
    recent = samples[-3:]
    if not recent:
        return 1.0
    observed = max(.25, min(3.0, median(recent)))
    return (1 + len(recent) * observed) / (1 + len(recent))


def plan(days, rows, adjustments):
    """Attach estimates and an ordered shortlist. No exercise is ever time-gated."""
    by_id = {t['id']: t for d in days for t in d['tasks'] + d['practice']}
    per_day = {d['day']: [] for d in days}
    for d in days:
        if slot := d.get('placement'):
            by_id[slot['id']] = dict(day=d['day'],seconds=0)
    for d in days:
        for t in d['tasks'] + d['practice']:
            t['day'] = d['day']
            t['seconds'] = 0
    for row in reversed(rows):  # SQLite returns latest first
        task = by_id.get(row['exercise'])
        if task is None or row['mode']=='review':
            continue
        # Old clients recorded wall time. Discard gaps of over an hour, and
        # allow the learner to correct totals, e.g. after a long paper trace.
        seconds = row['seconds']
        if seconds <= 3600:
            task['seconds'] += seconds
            per_day[task['day']].append((row['id'], seconds))

    guided_samples, lab_samples = [], []
    for d in days:
        n = d['day']
        base = GUIDED[n-1]
        adjustment = adjustments.get(n)
        readings = per_day[n]
        elapsed = sum(sec for _,sec in readings)
        if adjustment is not None:
            elapsed = 60 * adjustment['minutes'] + sum(
                sec for num,sec in readings if num > adjustment['last_id'])
        guided, labs = d['tasks'], d['practice']
        spent = round(elapsed / 60)
        remaining = max(0, FOCUS - spent)

        # Project guided and independent work separately. A quick syntax quiz
        # should not collapse the estimate of a blank-file challenge.
        weights = sum(t['minutes'] for t in guided)
        speed = _factor(guided_samples)
        for t in guided:
            estimate = t['minutes'] / weights * base * speed
            t['minutes'] = max(1, round(estimate))
        if all(t['done'] for t in guided):
            measured = sum(t['seconds'] for t in guided)
            if adjustment is not None and not any(t['seconds'] for t in labs):
                measured = elapsed
            if measured >= 60:
                guided_samples.append(measured / (base * 60))

        for t in labs:
            nominal = t['minutes']
            if t['done'] and t['seconds'] >= 60:
                lab_samples.append(t['seconds'] / (nominal * 60))
        for t in labs:
            t['minutes'] = max(5, round(t['minutes'] * _factor(lab_samples)))

        # Don't allocate a second full estimate when already partway through a task.
        for t in guided + labs:
            if not t['done']:
                t['minutes'] = max(1, t['minutes'] - round(t['seconds']/60))
        left = remaining - sum(t['minutes'] for t in guided if not t['done'] and not t.get('optional'))
        available = [t for t in labs if not t['done']]
        # Resume a partially attempted lab first. Each other lab stands alone.
        available.sort(key=lambda t: not t.get('attempts'))
        picks = []
        for t in available:
            if left > 0 and t['minutes'] <= left + 5:
                picks.append(t['id'])
                left -= t['minutes']
        d['pace'] = dict(target=TARGET, reserve=RESERVE, spent=spent,
                         remaining=remaining, adjusted=adjustment is not None,
                         timed=bool(elapsed), suggested=picks,
                         calibrated=bool(guided_samples or lab_samples))
