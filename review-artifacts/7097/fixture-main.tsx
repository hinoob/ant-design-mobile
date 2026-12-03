import React from 'react'
import { createRoot } from 'react-dom/client'
import Tabs from '@tabs-under-test'
import '../ant-design-mobile/src/global'

const params = new URLSearchParams(location.search)
const direction = params.get('direction') === 'rtl' ? 'rtl' : 'ltr'
const activeLineMode = params.get('mode') || 'auto'
const titles = params.has('long')
  ? ['Espresso', 'Coffee Latte', 'Cappuccino', 'Americano', 'Flat White', 'Caramel Macchiato', 'Cafe Mocha']
  : ['Fruits', 'Vegetables', 'Animals']
document.body.style.margin = '0'
if (params.has('border')) {
  const style = document.createElement('style')
  style.textContent = '.adm-tabs-tab-list { border: 5px solid #888; }'
  document.head.appendChild(style)
}
createRoot(document.getElementById('root')!).render(
  <Tabs direction={direction} activeLineMode={activeLineMode}>
    {titles.map((title, i) => <Tabs.Tab key={String(i)} title={title}>{title}</Tabs.Tab>)}
  </Tabs>
)
