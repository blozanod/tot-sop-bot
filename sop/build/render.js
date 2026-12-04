// Render the HTML figures to PNG at 2x, for the Word document.
//   node sop/build/render.js
const { chromium } = require('playwright');
const path = require('path');

const here = __dirname;
const out = path.join(here, '..', 'figures');
const figs = [
  ['panel_overview.html', 'panel_overview.png'],
  ['flowchart.html', 'flowchart.png'],
];

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1100, height: 800 }, deviceScaleFactor: 2 });
  for (const [src, dst] of figs) {
    await page.goto('file://' + path.join(here, src));
    await page.evaluate(() => document.fonts.ready);
    await page.waitForTimeout(150);
    const body = await page.$('body');
    await body.screenshot({ path: path.join(out, dst) });
    const box = await body.boundingBox();
    console.log(dst, Math.round(box.width), 'x', Math.round(box.height), 'css px');
  }
  await browser.close();
})();
