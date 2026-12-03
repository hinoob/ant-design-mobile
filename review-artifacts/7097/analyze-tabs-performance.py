import collections
import json
import pathlib
import statistics

ROOT = pathlib.Path(__file__).resolve().parent / 'tabs-performance'
data = json.loads((ROOT / 'results.json').read_text())
report = []
for case in data['results']:
    trace = json.loads((ROOT / 'traces' / (case['name'] + '.json')).read_text())
    events = trace['traceEvents']
    marks = {e['name']: e for e in events if e['name'].startswith('tabs-')}
    pending_frames = {}
    frames = []
    for event in sorted((e for e in events if e['name'] == 'PipelineReporter'), key=lambda e: e['ts']):
        key = (event['pid'], json.dumps(event.get('id2'), sort_keys=True))
        if event['ph'] == 'b':
            if key in pending_frames:
                raise ValueError('Overlapping PipelineReporter IDs')
            pending_frames[key] = event
        elif event['ph'] == 'e' and key in pending_frames:
            begin = pending_frames.pop(key)
            frames.append({
                'pid': begin['pid'],
                'start': begin['ts'],
                'end': event['ts'],
                'state': begin.get('args', {}).get('frame_reporter', {}).get('state', 'UNKNOWN'),
            })
    switches = []
    for switch in case['switches']:
        start = marks['tabs-start:' + switch['id']]['ts']
        end = marks['tabs-end:' + switch['id']]['ts']
        renderer = marks['tabs-start:' + switch['id']]['pid']
        inside = [e for e in events if e['pid'] == renderer and start <= e['ts'] < end]
        layouts = [e for e in inside if e['name'] == 'Layout' and e['ph'] == 'X']
        # The begin event carries the final state, but count at completion so
        # an in-flight frame crossing the start mark is not silently omitted.
        frame_states = collections.Counter(
            frame['state'] for frame in frames
            if frame['pid'] == renderer and start <= frame['end'] < end
        )
        switches.append({
            'id': switch['id'],
            'layoutCount': len(layouts),
            'layoutTotalMs': sum(e.get('dur', 0) for e in layouts) / 1000,
            'layoutMaxMs': max((e.get('dur', 0) for e in layouts), default=0) / 1000,
            'frameStates': dict(frame_states),
            'rafIntervalsMs': switch['intervalsMs'],
        })
    states = collections.Counter()
    intervals = []
    for switch in switches:
        states.update(switch['frameStates'])
        intervals.extend(switch['rafIntervalsMs'])
    report.append({
        **{k: case[k] for k in ['name', 'variant', 'direction', 'long', 'mode']},
        'switchCount': len(switches),
        'layoutCountPerSwitch': statistics.mean(s['layoutCount'] for s in switches),
        'layoutTotalMsPerSwitch': statistics.mean(s['layoutTotalMs'] for s in switches),
        'layoutMaxSingleMs': max(s['layoutMaxMs'] for s in switches),
        'frameStates': dict(states),
        'droppedFrameMarkersInCapture': [
            {'timestamp': e['ts'], **e.get('args', {})}
            for e in events if e['name'] == 'DroppedFrame' and e['pid'] == marks['tabs-start:' + case['switches'][0]['id']]['pid']
        ],
        'rafP95Ms': sorted(intervals)[int((len(intervals) - 1) * .95)],
        'rafMaxMs': max(intervals),
        'rafGapsOver25Ms': sum(t > 25 for t in intervals),
        'rafIntervalCount': len(intervals),
        'switches': switches,
    })
    # Share one switch per variant, retaining timeline/frame/flow and metadata
    # events, but dropping unrelated cc internals and process command lines.
    if case['direction'] == 'ltr' and case['mode'] == 'fixed':
        start = marks['tabs-start:' + case['switches'][0]['id']]['ts'] - 50000
        end = marks['tabs-end:' + case['switches'][0]['id']]['ts'] + 50000
        shared = {
            'traceEvents': [e for e in events if e['ph'] == 'M' or (start <= e['ts'] <= end and (
                'devtools.timeline' in e.get('cat', '') or
                'user_timing' in e.get('cat', '') or
                e['name'] == 'PipelineReporter'
            ))],
            'metadata': {k: v for k, v in trace.get('metadata', {}).items() if k in {
                'cpu-num-cores', 'cpu-vendor', 'os-arch', 'os-version', 'user-agent', 'clock-domain'
            }},
        }
        suffix = '-tab-switch-trace.json' if case['long'] else '-short-tab-switch-trace.json'
        (ROOT / (case['variant'] + suffix)).write_text(json.dumps(shared, separators=(',', ':')))
output = {k: v for k, v in data.items() if k != 'results'}
output['host'] = {'cpu': 'Apple M4', 'os': 'macOS 27.2.1'}
output['cases'] = report
(ROOT / 'summary.json').write_text(json.dumps(output, indent=2))
print('| Direction / list / mode | Variant | Layouts / switch | Layout ms / switch | Max Layout ms | STATE_DROPPED reports | STATE_PRESENTED_PARTIAL reports | rAF p95 ms |')
print('| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |')
for case in report:
    states = case['frameStates']
    dropped = states.get('STATE_DROPPED', 0)
    partial = states.get('STATE_PRESENTED_PARTIAL', 0)
    print(f"| {case['direction']} / {'scrollable' if case['long'] else 'short'} / {case['mode']} | {case['variant']} | {case['layoutCountPerSwitch']:.1f} | {case['layoutTotalMsPerSwitch']:.3f} | {case['layoutMaxSingleMs']:.3f} | {dropped} | {partial} | {case['rafP95Ms']:.2f} |")
