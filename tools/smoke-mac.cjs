// Optional headless check against the package extracted on the runner.
const { chromium } = require('playwright-core');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const assert = require('node:assert/strict');

(async () => {
  const [url, folder] = process.argv.slice(2);
  const browser = await chromium.launch({channel:'chrome', headless:true, args:['--mute-audio']});
  try {
    const page = await browser.newPage({viewport:{width:1366,height:845}});
    page.setDefaultTimeout(25000);
    await page.goto(pathToFileURL(path.join(folder, 'Manuale.html')).href+'?lang=de');
    assert.equal(await page.locator('#vf-guide-copy').getAttribute('lang'), 'de');
    await page.selectOption('#vf-guide-language','ja');
    assert.equal(await page.locator('#vf-guide-copy').getAttribute('lang'), 'ja');
    await page.addInitScript(() => localStorage.setItem('vf-first-setup-v3','1'));
    await page.goto(url);
    await page.waitForTimeout(1700);
    if(await page.locator('#vf-language').isVisible()){
      await page.selectOption('#vf-locale','en');
      await page.click('#vf-language button.primary');
      await page.waitForSelector('#vf-language',{state:'hidden'});
    }
    if(await page.locator('#first-skip').isVisible()) await page.click('#first-skip');
    await page.locator('[data-view="scalette"]:visible').first().click();
    await page.setInputFiles('#vf-set-file',path.join(folder,'Quattro-accordi.vfset'));
    await page.waitForFunction(() => view==='live' && !!liveSong?.fileAudio && !!mixer && !mixer.loading);
    await page.click('#live-play');
    await page.waitForFunction(() => !!mixer?.playing && mixer.engine?.currentPosition()>.45);
    assert.equal(await page.locator('.vf-chord-row b').count(),4);
    console.log("PASS browser: manual, setlist, audio clock and 4 chords");
  } finally { await browser.close(); }
})().catch(err => {console.error(err);process.exitCode=1;});
