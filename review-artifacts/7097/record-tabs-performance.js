async hostPage => {
  const browser = hostPage.context().browser()
  const probe = hostPage.url().includes('probe')
  const context = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true })
  const page = await context.newPage()
  const cdp = await context.newCDPSession(page)
  const version = await cdp.send('Browser.getVersion')
  await cdp.send('Emulation.setCPUThrottlingRate', { rate: 6 })
  const results = []
  try {
    for (const direction of (probe ? ['ltr'] : ['ltr', 'rtl'])) {
      for (const long of (probe ? [true] : [false, true])) {
        for (const mode of (probe ? ['auto'] : ['auto', 'fixed'])) {
          // Alternate baseline/fixed order between configurations.
          const variants = probe ? ['fixed'] : (results.length / 2 % 2 ? ['fixed', 'baseline'] : ['baseline', 'fixed'])
          for (const variant of variants) {
            const name = [variant, direction, long ? 'scrollable' : 'short', mode].join('-')
            await page.goto('http://127.0.0.1:5174/' + variant + '/?direction=' + direction + '&mode=' + mode + (long ? '&long' : ''))
            await page.getByRole('tab').first().waitFor()
            // Warm up both animations and reset to the first tab before tracing.
            await page.evaluate(async () => {
              const tabs = [...document.querySelectorAll('[role=tab]')]
              tabs[tabs.length - 1].click()
              await new Promise(resolve => setTimeout(resolve, 650))
              tabs[0].click()
              await new Promise(resolve => setTimeout(resolve, 650))
            })
            await cdp.send('Tracing.start', {
              categories: 'devtools.timeline,disabled-by-default-devtools.timeline,disabled-by-default-devtools.timeline.frame,blink.user_timing,cc,benchmark',
              options: 'record-as-much-as-possible',
              transferMode: 'ReturnAsStream',
            })
            const switches = await page.evaluate(async ({ name, count }) => {
              const tabs = [...document.querySelectorAll('[role=tab]')]
              const switches = []
              for (let i = 0; i < count; i++) {
                const id = name + '-' + i
                const timestamps = []
                let recording = true
                await new Promise(resolve => requestAnimationFrame(t => {
                  timestamps.push(t)
                  performance.mark('tabs-start:' + id)
                  tabs[i % 2 === 0 ? tabs.length - 1 : 0].click()
                  const tick = t => {
                    if (!recording) return
                    timestamps.push(t)
                    requestAnimationFrame(tick)
                  }
                  requestAnimationFrame(tick)
                  setTimeout(resolve, 550)
                }))
                recording = false
                performance.mark('tabs-end:' + id)
                const intervals = timestamps.slice(1).map((t, i) => t - timestamps[i])
                switches.push({ id, intervalsMs: intervals })
              }
              return switches
            }, { name, count: probe ? 1 : 10 })
            const completed = new Promise(resolve => cdp.once('Tracing.tracingComplete', resolve))
            await cdp.send('Tracing.end')
            const { stream } = await completed
            let json = ''
            for (;;) {
              const chunk = await cdp.send('IO.read', { handle: stream })
              if (chunk.base64Encoded) throw new Error('Unexpected base64 trace')
              json += chunk.data
              if (chunk.eof) break
            }
            await cdp.send('IO.close', { handle: stream })
            const response = await page.request.post('http://127.0.0.1:5174/__trace/' + name + '.json', { data: json, headers: { 'content-type': 'application/json' } })
            if (response.status() !== 201) throw new Error('Could not save trace')
            const trace = JSON.parse(json)
            const eventCounts = {}
            for (const event of trace.traceEvents) eventCounts[event.name] = (eventCounts[event.name] || 0) + 1
            results.push({ name, variant, direction, long, mode, switches, eventCounts })
          }
        }
      }
    }
  } finally {
    await cdp.send('Emulation.setCPUThrottlingRate', { rate: 1 })
    await context.close()
  }
  return { browser: version, cpuSlowdown: 6, viewport: { width: 390, height: 844 }, dpr: 3, productionBuild: true, physicalDevice: false, results }
}
