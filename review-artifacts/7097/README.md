# Tabs performance evidence for ant-design-mobile #7097

This is a desktop CPU-throttling comparison, **not a low-end physical-device trace**. The requested low-end hardware measurement remains outstanding.

## Setup

- Host: Apple M4, macOS 27.2.1.
- Browser: headless Chrome 158.0.8127.89, Playwright CLI.
- CPU: CDP `Emulation.setCPUThrottlingRate`, rate 6. This is a relative slowdown on this host, without device calibration.
- Viewport: 390 × 844 CSS pixels, DPR 3, touch/mobile context.
- React 18.2.0 production builds, served locally, with the same fixture and dependencies. No other builds or test suites ran during capture.
- Baseline: upstream commit `6b73acf340a02e1d0d94476c040e4f9007452dc0` using transform `x`.
- Patched: commit `5c974a91221fd3f3bed58dde518eae087f38688c`, using left/right, clientWidth and a memoized RTL interpolation.
- Eight configurations per variant: LTR/RTL × three short or seven scrollable tabs × auto/fixed active-line width. Ten first-to-last/last-to-first switches per configuration: 80 switches per variant, 160 total.
- Both directions are warmed up before capture. Baseline/patched order alternates between configurations. Each switch has a 550ms marked measurement window.

## How metrics are counted

`Layout` events are counted in the measured page's renderer between `tabs-start:*` and `tabs-end:*` user-timing marks. Layout ms/switch is the mean **sum** of Layout event durations in one switch; Max Layout ms is the maximum **individual** Layout event in that configuration.

Frame states come from the same renderer's `PipelineReporter` events. Begin/end events are paired by process and async ID; final states are assigned to the window in which the report **ends**, including in-flight frames that started before the start mark. `STATE_DROPPED` and `STATE_PRESENTED_PARTIAL` are reported separately. `STATE_NO_UPDATE_DESIRED` is not treated as dropped. Columns aggregate all ten switches in that row. These are pipeline **report** counts; forked reports can refer to the same compositor frame sequence, so they must not be summed as unique display frames.

The raw captures' `DroppedFrame` markers are also retained in `summary.json`, including boundary markers just before the first start mark. Both observed markers have `hasPartialUpdate: true`.

The rAF column is the 95th percentile of requestAnimationFrame timestamp intervals. These intervals do not replace compositor frame-state statistics.

## Results

| Direction / list / mode | Variant | Layouts / switch | Layout ms / switch | Max Layout ms | STATE_DROPPED reports | STATE_PRESENTED_PARTIAL reports | rAF p95 ms |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| ltr / short / auto | baseline | 14.0 | 1.200 | 1.094 | 0 | 0 | 16.70 |
| ltr / short / auto | fixed | 14.0 | 1.389 | 1.389 | 0 | 0 | 16.70 |
| ltr / short / fixed | fixed | 14.0 | 1.346 | 1.283 | 1 | 13 | 16.70 |
| ltr / short / fixed | baseline | 1.0 | 0.338 | 1.032 | 0 | 0 | 16.80 |
| ltr / scrollable / auto | baseline | 24.0 | 2.698 | 1.253 | 0 | 0 | 16.70 |
| ltr / scrollable / auto | fixed | 14.0 | 2.226 | 1.272 | 0 | 0 | 16.70 |
| ltr / scrollable / fixed | fixed | 14.0 | 1.278 | 1.169 | 0 | 0 | 16.70 |
| ltr / scrollable / fixed | baseline | 1.0 | 0.167 | 1.205 | 0 | 0 | 16.70 |
| rtl / short / auto | baseline | 14.0 | 2.659 | 1.205 | 0 | 0 | 16.70 |
| rtl / short / auto | fixed | 14.0 | 1.645 | 1.279 | 1 | 13 | 16.70 |
| rtl / short / fixed | fixed | 14.0 | 1.285 | 1.171 | 0 | 0 | 16.70 |
| rtl / short / fixed | baseline | 1.0 | 0.213 | 1.075 | 0 | 0 | 16.70 |
| rtl / scrollable / auto | baseline | 23.7 | 2.237 | 1.266 | 0 | 0 | 16.80 |
| rtl / scrollable / auto | fixed | 24.0 | 2.062 | 1.273 | 0 | 0 | 16.80 |
| rtl / scrollable / fixed | fixed | 22.2 | 2.572 | 1.419 | 0 | 0 | 16.80 |
| rtl / scrollable / fixed | baseline | 1.0 | 0.523 | 1.197 | 0 | 0 | 16.70 |

Fixed-width lines add layout work: baseline averages 1 Layout/switch, while patched averages 14–22.2. Patched cumulative Layout time is 1.278–2.572ms/switch in those configurations. Auto mode already animates width, so the baseline also performs layout.

Across all 80 switches per variant, the baseline has 1,895 fully presented, 0 partially presented and 0 dropped pipeline reports. The patched variant has 1,907 fully presented, **26 partially presented and 2 dropped reports**. The dropped/partial reports occur in patched LTR/short/fixed (1/13) and RTL/short/auto (1/13).

The complete captures also contain **two `DroppedFrame` markers**, both with `hasPartialUpdate: true`, one in each of those patched configurations. No `DroppedFrame` marker with `hasPartialUpdate: false` was observed. The PipelineReporter report counters and these markers are distinct statistics, not interchangeable counts of unique display frames. Neither variant has a measured rAF interval over 25ms; the maximum is 16.8ms.

These results show the additional layout cost and the observed dropped/partial presentations. They do not establish equivalent performance on low-end hardware or WebKit/iOS. A physical low-end-device capture is still needed for that review request.

## Files

- `summary.json`: all configuration and per-switch measurements, raw rAF intervals and Chromium frame-state counters.
- `baseline-tab-switch-trace.json` / `fixed-tab-switch-trace.json`: first LTR scrollable/fixed-width switch for each variant.
- `baseline-short-tab-switch-trace.json` / `fixed-short-tab-switch-trace.json`: first LTR short/fixed-width switch for each variant, including the configuration with partial presentations.
- The shared traces retain timeline, frame, user timing, flow and process/thread metadata around one switch (50ms padding on each side), omitting unrelated cc internals and process command lines. Import either JSON into Chrome DevTools Performance via Load profile.
- `record-tabs-performance.js` and `analyze-tabs-performance.py`: capture and analysis logic.

Full traces for all sixteen captures are retained in the local delivery alongside the production fixtures. The shared traces and measurements can be inspected without running the fixture.
