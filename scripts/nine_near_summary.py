"""Summarize one reverse replay using only its recorded solver observations."""


def _contact(events, dt, end):
    """Count half-open intervals from first return contact to the observed end."""
    limit = round(end/dt)
    ticks = [round(e['s']/dt) for e in events]
    if (not ticks or ticks[0] != 0 or ticks[-1] > limit
            or any(i >= j for i, j in zip(ticks, ticks[1:]))
            or any(abs(t*dt-e['s']) > 1e-9 for t, e in zip(ticks, events))):
        raise ValueError('Invalid contact history')
    first = next((i for i,e in enumerate(events) if e['s'] >= 12 and e['mode'] != 'free'), None)
    if first is None:
        return None, None, None
    if events[first-1]['mode'] != 'free':
        raise ValueError('Missing flight before touchdown')
    gaps = [[ticks[i], ticks[i+1] if i+1 < len(ticks) else limit]
            for i in range(first+1, len(ticks))
            if events[i]['mode'] == 'free' and ticks[i] < limit]
    return events[first]['s'], gaps, 1000*dt*sum(z-a for a,z in gaps)


def summarize(record):
    """Report foot forces relative to the initial tensioned stance.

    The reading gate can abort the run before a trip trace is returned. The
    independent mode history still records the approach in that case.
    """
    dt, events = record['dt'], record['events']
    obs, trip = record['observed'], record['trip']
    if trip is None:
        stage, stop, end = 'reading', record['noEstimate'], 22.
        if not obs or not stop:
            raise ValueError('Missing rejected reading')
    else:
        stop, end = trip['stop'], trip['end']
        if stop:
            stage = 'after reading' if obs else 'before reading'
        elif end == 24 and obs:
            stage = 'complete'
        else:
            raise ValueError('Incomplete replay without a stop')
    first, gaps, free = _contact(events, dt, end)
    if obs and (end < 22 or obs['mode'] != next(e['mode'] for e in reversed(events) if e['s'] <= 22)):
        raise ValueError('Contact history differs from reading')
    position_error = 1000*(obs['usedM']-obs['location']) if 'usedM' in obs else None
    paid_error = obs['paidMm']-1000*record['referenceM'] if obs else None

    final = low = high = rise = landing = None
    if trip is not None:
        rise = trip['stats']['maxRiseMm']
        if first is not None:
            landing = trip.get('observation')
            if landing and landing.get('first') is None:
                # The force threshold for a measured impulse is a separate test.
                landing = None
        if stage == 'complete':
            initial = trip['initialLoadN']
            last = trip['trace'][-1]
            if initial <= 0 or last['s'] != end or trip['pause']['count'] != 1 + round(1/dt):
                raise ValueError('Missing final support or incomplete one-second hold')
            final = 100*last['loadN']/initial
            low = 100*trip['stats']['minHoldLoadN']/initial
            high = 100*trip['stats']['maxHoldLoadN']/initial
            if not low <= final <= high:
                raise ValueError('Final force outside recorded hold range')
    return dict(stage=stage, stop=stop, endS=end, firstS=first, freeMs=free, gaps=gaps,
                footN=obs.get('loadN'), mode=obs.get('mode'), finalPercent=final,
                lowPercent=low, highPercent=high, riseMm=rise, positionErrorMm=position_error,
                paidErrorMm=paid_error, landing=landing)
