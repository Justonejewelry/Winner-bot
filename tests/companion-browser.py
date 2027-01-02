"""Run with python3 tests/companion-browser.py using synthetic local responses only."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]


def route(r):
    url = r.request.url
    if url == 'https://app.invalid/':
        r.fulfill(path=root / 'index.html', content_type='text/html')
    elif url == 'https://app.invalid/scripts/discovery-evidence.js':
        r.fulfill(path=root / 'scripts/discovery-evidence.js', content_type='application/javascript')
    else:
        r.abort()


def check(browser, mode):
    page = browser.new_page(viewport={'width': 390, 'height': 844}, service_workers='block')
    page.set_default_timeout(3000)
    page.route('**/*', route)
    page.add_init_script("localStorage.setItem('chica.clearview.v1',JSON.stringify({mode:'"+mode+"',size:'40',guide:'done',one:false}))")
    page.goto('https://app.invalid/', wait_until='networkidle')
    page.evaluate("""() => {
      tab('samples');
      window.open=()=>{window.attempts++;return null};
      window.attempts=0;
      const today=localDateStr();
      const rows=['first','second','unknown','fee','expired'].map(id=>({
        id,title:id,url:'https://listing.invalid/'+id,sampleRoute:'direct',sampleCheckedOn:today,
        sampleOfferUrl:id==='first'?'https://brand.invalid/'+id+'?'+('long-destination-token-'.repeat(30)):'https://brand.invalid/'+id,sampleEvidenceType:'official',
        sampleEvidenceUrl:'https://brand.invalid/rules',sampleCostEvidence:id==='unknown'?'unknown':'free-delivery',
        requiredCost:id==='fee'?5:0,sampleOfferDeadline:id==='expired'?'2020-01-01':'',
        evidence:{schemaVersion:1,costState:'source-reports-free-delivery',costCheckedOn:today}
      }));
      discoveryData={generatedAt:new Date().toISOString(),items:rows};discoveryLoadState='loaded';
      // Synthetic rows model a fresh network response, including on transport-aware builds.
      if(typeof discoveryTransport!=='undefined')discoveryTransport='network';
      const renderRows=()=>rows.map(row=>sampleCard(row,sampleOfferInfo(row))).join('');
      const current=discoveryData.generatedAt;
      discoveryData.generatedAt='2000-01-01T00:00:00Z';
      if(renderRows().includes('data-companion-action'))throw Error('Stale guide exposed');
      discoveryData.generatedAt=current;
      $('sampleList').innerHTML=renderRows();
      Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async()=>{throw Error()}}});
    }""")
    links = page.locator('#samples [data-companion-action]')
    assert links.count() == 2, page.locator('#sampleList').inner_text()
    assert page.evaluate("""() => {
      const ref=document.querySelector('#samples a[href="https://brand.invalid/rules"]');
      let bypass=false;
      document.addEventListener('click',e=>{bypass=!e.defaultPrevented;e.preventDefault()},{once:true});
      ref.click();return bypass&&!$('companionDialog').open;
    }""")
    first = links.first
    first.focus()
    first.press('Enter')
    destination = page.locator('#companionDestination')
    assert destination.evaluate("e => getComputedStyle(e).overflowWrap === 'anywhere'")
    assert destination.evaluate("e => e.scrollWidth <= e.clientWidth")
    page.keyboard.press('Escape')
    radio = page.locator('.companion-return input').first
    assert radio.is_disabled()
    for step in page.locator('[data-companion-step]').all():
        step.check()
    assert radio.is_disabled()
    page.locator('.companion-copy summary').click()
    field = page.locator('#companionName')
    field.fill('Synthetic')
    copy = page.locator('[data-companion-copy="name"]')
    status = page.locator('#companionStatus')
    for action in ['return false', 'throw Error()']:
        page.evaluate('() => { document.execCommand=()=>{'+action+'}; }')
        copy.click()
        assert 'Copy unavailable' in status.inner_text()
        assert field.evaluate('e=>e.selectionEnd-e.selectionStart') == 9
    page.evaluate('() => { navigator.clipboard.writeText=async()=>{}; }')
    copy.click()
    assert status.inner_text() == 'Copied name.'
    page.evaluate("() => { window.open=()=>{throw Error('blocked')}; }")
    page.locator('#companionOpen').click()
    assert radio.is_disabled() and 'Could not request' in status.inner_text()
    page.evaluate('() => { window.open=()=>{window.attempts++;return null}; }')
    page.locator('#companionOpen').click()
    assert radio.is_enabled() and page.evaluate('window.attempts') == 1
    assert 'cannot tell' in status.inner_text()
    radio.check()
    assert 'No entry' in status.inner_text()
    page.keyboard.press('Escape')
    assert first.evaluate('e=>document.activeElement===e') and not field.input_value()
    links.nth(1).evaluate('e=>e.click()')
    assert radio.is_disabled() and page.locator('#companionOpen').is_disabled()
    page.locator('[data-companion-close]').first.click()
    first.evaluate('e=>e.click()')
    assert radio.is_disabled() and page.locator('#companionOpen').is_enabled()
    page.close()
    print(mode, 'passed')


if __name__ == '__main__':
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'))
        for mode in ('standard', 'clear'):
            check(browser, mode)
        browser.close()
