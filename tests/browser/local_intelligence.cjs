'use strict';
const {chromium} = require(process.env.PLAYWRIGHT_PATH || 'playwright');
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');

(async () => {
  const base = process.env.TEST_BASE_URL || 'http://127.0.0.1:8149';
  if (new URL(base).hostname !== '127.0.0.1') throw Error('Local test server required.');
  const out = process.env.SCREENSHOT_DIR;
  fs.mkdirSync(out,{recursive:true});
  const browser = await chromium.launch({channel:'chrome',headless:true});
  try {
    const page = await browser.newPage({viewport:{width:1440,height:1000}});
    const errors=[];
    page.on('pageerror',e=>errors.push(e.message));
    page.on('requestfailed',r=>{if(r.failure()?.errorText!=='net::ERR_ABORTED')errors.push(r.method()+' '+r.failure()?.errorText)});
    page.setDefaultTimeout(20000);
    const shot=async name=>{await page.locator('#toast').waitFor({state:'hidden'});await page.screenshot({path:path.join(out,name+'.png')});};
    await page.goto(base);
    const csv=fs.readFileSync(path.resolve(__dirname,"../../data/interview_feedback.csv"));
    await page.locator('#csv-file').setInputFiles({name:'finance.csv',mimeType:'text/csv',buffer:Buffer.from(csv)});
    await page.getByText('The auditor must download invoices in CSV format.',{exact:true}).first().waitFor();
    await shot('01-feedback');
    await page.locator('[data-action="analyze"]').click();
    await page.waitForURL('**/#opportunities');
    const sid=await page.evaluate(()=>localStorage.getItem('productsense-session'));
    const saved=async()=> (await page.request.get(base+'/api/sessions/'+sid)).json();
    const grouped=await saved();
    assert.equal(grouped.status,'awaiting_approval');
    assert.ok(grouped.groups.every(g=>g.grouping_method.includes('MiniLM')));
    await page.locator('.ledger-preview summary').click();
    await page.locator('.ledger-preview h3').first().waitFor();
    await page.locator('#corrections').fill('Exclude PDF invoices from the first release.');
    await shot('02-opportunities');
    await page.locator('#approval-check').check();
    await page.locator('[data-action="approve"]').click();
    await page.waitForURL('**/#editor');
    const state=await saved();
    assert.ok(state.prd_markdown.includes('Exclude PDF invoices'));
    assert.ok(!state.prd_markdown.includes('Diagram authors'));
    await page.locator('[data-view="edit"]').click();
    const editor=page.locator('#markdown-editor');
    const md=(await editor.inputValue()).replace(/^- R1 —.*$/m,'- R1 — The auditor must never download invoices in CSV format. [F2]');
    assert.notEqual(md,state.prd_markdown);
    await editor.fill(md);
    await page.locator('#manual-scope-consent').check();
    await page.locator('[data-action="save"]').click();
    await page.waitForFunction(()=>document.querySelector('.save-status')?.textContent.includes('Saved'));
    await shot('03-editor');
    await page.locator('nav a[href="#evidence"]').click(); await shot('04-evidence');
    await page.locator('nav a[href="#traceability"]').click();
    let details=page.locator('.source-inspection[data-review-id="R1"]');
    await details.locator('summary').click();
    await details.getByText(/Other source to inspect/).waitFor();
    await shot('05-misplaced-citation');
    await page.locator('nav a[href="#editor"]').click();
    if (!(await editor.isVisible())) await page.locator('[data-view="edit"]').click();
    await editor.fill(md.replace('CSV format. [F2]','CSV format. [F1]'));
    await page.locator('#manual-scope-consent').check();
    await page.locator('[data-action="save"]').click();
    await page.waitForFunction(()=>document.querySelector('.save-status')?.textContent.includes('Saved'));
    for (const format of ['md','docx']) {
      const pending=page.waitForEvent('download');
      await page.locator('[data-export="'+format+'"]').first().click();
      const download=await pending;
      assert.equal(await download.failure(),null);
      assert.ok(fs.statSync(await download.path()).size>100);
    }
    await page.locator('nav a[href="#traceability"]').click();
    await details.locator('summary').click();
    await details.getByText(/Different negation wording/).waitFor();
    await details.getByRole('button',{name:'Check with local model'}).click();
    const output=await details.getByText(/quantized CPU/).innerText();
    await details.locator('[data-clauses]').click();
    await details.getByText(/Model suggestion:/).waitFor();
    await details.locator('[name=rationale]').fill('Synthetic QA: confirm the intended invoice action.');
    await details.getByText('Save review',{exact:true}).click();
    await details.getByText(/Review saved for version/).waitFor();
    await details.getByRole('button',{name:'Find related requirements'}).click();
    await details.getByText(/Closest wording by local embedding/).waitFor();
    if(process.env.TEST_LOCAL_WRITER){
      await details.getByRole('button',{name:'Find reports related to F1'}).click();
      await details.getByRole('status').filter({hasText:/F3/}).waitFor();
      await details.getByRole('button',{name:'Draft a proposal from F1'}).click();
      await details.getByText(/Source assigned by the server/).waitFor({timeout:125000});
    }
    await shot('06-local-model');
    await page.setViewportSize({width:390,height:844});
    for (const tab of ['feedback','opportunities','editor','evidence','traceability']) {
      await page.locator('nav a[href="#'+tab+'"]').click();
      if(tab==='traceability') await page.locator('.trace-table').waitFor();
      await page.evaluate(()=>scrollTo(0,0));
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false,tab);
      await shot('mobile-'+tab);
    }
    assert.deepEqual(errors,[]);
    const report={chrome:browser.version(),groups:grouped.groups.map(g=>g.evidence_ids),model_feedback:output,
      exports:['md','docx'],page_errors:errors,cloud_calls:(await saved()).calls_used};
    fs.writeFileSync(path.join(out,'browser.json'),JSON.stringify(report,null,2));
    console.log(report);
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
