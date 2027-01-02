"""Browser checks for WINNER's app shell. Run with playwright and chromium installed."""
import json, os, base64
from datetime import datetime, timezone
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, **({'executable_path':os.environ['CHROMIUM_PATH']} if os.environ.get('CHROMIUM_PATH') else {}))
    for name, dimensions in [('mobile', {'width': 390, 'height': 844}), ('desktop', {'width': 1440, 'height': 900})]:
        context = browser.new_context(viewport=dimensions, service_workers='block')
        stamp = datetime.now(timezone.utc).isoformat()
        report = {'generatedAt':stamp,'items':[
            {'id':'new-lead','title':'New example opportunity','url':'https://example.org/new','category':'Official resource directory','status':'listed','changeStatus':'new','verification':'Official government directory; program requirements vary','source':'Example public feed','qualityScore':80,'eligibility':'unknown','dateState':'none'},
            {'id':'old-lead','title':'Old example opportunity','url':'https://example.org/old','category':'Official resource directory','status':'listed','changeStatus':'unchanged','verification':'Official government directory; program requirements vary','source':'Example public feed','qualityScore':80,'eligibility':'unknown','dateState':'none'},
            {'id':'sprite-example','title':'FREE 20oz Sprite','url':'https://www.freeflys.com/free-samples/free-20oz-sprite/','category':'Free sample — official offer review required','status':'listed','changeStatus':'unchanged','verification':'Directory listing; brand offer not independently verified','source':'Freeflys sample directory','qualityScore':40,'eligibility':'unknown','dateState':'none'},
            {'id':'neilmed-example','title':'FREE NeilMed Sinus Rinse Kit or NasaFlo Neti Pot','url':'https://www.freeflys.com/free-samples/free-neilmed-sinus-rinse-bottle-kit/','category':'Free sample — official offer review required','status':'listed','changeStatus':'unchanged','verification':'Directory listing; brand offer not independently verified','source':'Freeflys sample directory','qualityScore':40,'eligibility':'unknown','dateState':'none'},
            {'id':'kong-example','title':'FREE KONG Toy for Dogs or Cats','url':'https://www.freeflys.com/free-stuff-freebies/free-kong-toy-for-dogs-or-cats/','category':'Free sample — official offer review required','status':'listed','changeStatus':'unchanged','verification':'Directory listing; brand offer not independently verified','source':'Freeflys sample directory','qualityScore':40,'eligibility':'unknown','dateState':'none'},
            {'id':'property-example','title':'Unclaimed Property Search','url':'https://example.org/property','category':'Official recovery directory','purpose':'Recovery','geography':'nationwide','status':'directory','changeStatus':'unchanged','verification':'Official government directory; program requirements vary','source':'Example public feed','qualityScore':80,'eligibility':'unknown','dateState':'none'},
            {'id':'wages-example','title':'Workers Owed Wages','url':'https://example.org/wages','category':'Official recovery directory','purpose':'Recovery','geography':'nationwide','status':'directory','changeStatus':'unchanged','verification':'Official government directory; program requirements vary','source':'Example public feed','qualityScore':80,'eligibility':'unknown','dateState':'none'},
            {'id':'sweep-direct','title':'Sponsor campaign test','url':'https://www.infinitesweeps.com/sweepstake/999-test.html','entryUrl':'https://example.org/sponsor/entry','rulesUrl':'https://example.org/sponsor/rules','entryLinkStatus':'sponsor-located','category':'Sweepstakes — daily entry','status':'listed','changeStatus':'unchanged','verification':'Not sponsor-verified','source':'Example public feed','qualityScore':40,'eligibility':'unknown','dateState':'none'},
            {'id':'sweep-unresolved','title':'Unresolved sweep test','url':'https://www.infinitesweeps.com/sweepstake/998-test.html','category':'Sweepstakes — daily entry','status':'listed','changeStatus':'unchanged','verification':'Not sponsor-verified','source':'Example public feed','qualityScore':40,'eligibility':'unknown','dateState':'none'}
            ,{'id':'sweep-rules-only','title':'Manual email entry test','url':'https://www.infinitesweeps.com/sweepstake/997-test.html','rulesUrl':'https://example.org/manual-rules','entryLinkStatus':'rules-located','entryMethod':'manual-email','category':'Sweepstakes — daily entry','status':'listed','changeStatus':'unchanged','source':'Example public feed','dateState':'none'}
            ,{'id':'test-program','title':'Official tester fixture','url':'https://example.org/testing','sourceUrl':'https://example.org/testing','category':'Free sample / product testing directory','status':'directory','source':'Tester (official program)','verification':'Official program page; availability and selection are not guaranteed','summary':'Selection required.'}
        ],'errors':[],'sources':[],'intelligence':{'schemaVersion':1,'summary':{'new':1,'updated':0,'reappeared':0,'records':11,'notReturned':0,'sourcesHealthy':1,'sourcesChecked':3,'sourcesWithWarnings':2},'sourceHealth':[{'name':'Example public feed','status':'ok','recordsSeen':9,'consecutiveWarnings':0,'lastHealthyAt':stamp},{'name':'Empty fixture RSS','status':'empty','recordsSeen':0,'consecutiveWarnings':5},{'name':'Partial fixture API','status':'partial','recordsSeen':1,'consecutiveWarnings':2,'lastHealthyAt':stamp},{'name':'Reference directory fixture','status':'directory','recordsSeen':0}],'history':[]}}
        # Synthetic route evidence: a direct offer, an unresolved lead, and a manual enrollment.
        for item in report['items']:
            if item['id'] in ('neilmed-example','kong-example'):
                item.update(sampleRoute='direct' if item['id']=='neilmed-example' else 'manual',
                            sampleCheckedOn=stamp[:10],sampleOfferUrl='https://brand.example.org/request',
                            sampleEvidenceUrl='https://brand.example.org/terms',sampleEvidenceType='official',
                            sampleCostEvidence='free-item',sampleOfferNote='Fixture evidence; delivery not confirmed.')
        report['intelligence']['sourceHealth'].append({'name':'Retired source fixture','status':'paused','recordsSeen':0,'reason':'Replaced by another source.'})
        report['intelligence']['retainedLeads']=[{'title':'Last known sample fixture','url':'https://example.org/old-sample','source':'Empty fixture RSS','status':'stale-reference','lastSeenAt':stamp}]
        context.route('**/data/discoveries.json*', lambda route: route.fulfill(status=200, content_type='application/json', body=json.dumps(report)))
        page = context.new_page()
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto('http://127.0.0.1:8765/', wait_until='networkidle')
        # Verify first-run display choice, then continue all existing standard-mode regressions.
        page.locator('#cvDialog').wait_for(state='visible')
        assert page.locator('#cvChoice').is_visible()
        assert page.locator('#cvSetup').is_hidden()
        page.locator('#cvChooseStandard').click()
        assert page.locator('#cvDialog').is_hidden()
        assert not errors, errors
        assert page.title().startswith("Chica Ching")
        assert page.locator("header .brand h1").inner_text() == "Chica Ching"
        mark = page.locator('header .brandmark img')
        mark.wait_for(state='visible')
        assert mark.get_attribute('src') == 'assets/chica-map-green.svg'
        assert mark.get_attribute('alt') == 'Chica Ching logo'
        page.wait_for_function("document.querySelector('header .brandmark img').naturalWidth === 512")
        # Render the embedded exact source + sRGB filter in Chromium, not a string-only check.
        pixels = mark.evaluate("""img => {
          const canvas=document.createElement('canvas'); canvas.width=canvas.height=512;
          const ctx=canvas.getContext('2d'); ctx.drawImage(img,0,0,512,512);
          return [[150,270],[255,70],[300,300]].map(([x,y])=>Array.from(ctx.getImageData(x,y,1,1).data));
        }""")
        assert all(abs(a-b)<=3 for a,b in zip(pixels[0], [53,208,127,255])), pixels
        assert all(abs(a-b)<=3 for a,b in zip(pixels[1], [255,255,255,255])), pixels
        assert all(abs(a-b)<=3 for a,b in zip(pixels[2], [0,0,0,255])), pixels
        print('Exact Chica mascot rendered with green cape; neutral silhouette preserved',name,pixels)
        palette=page.evaluate("""() => {const css=getComputedStyle(document.documentElement); return [css.getPropertyValue('--bg').trim(),css.getPropertyValue('--accent').trim()]}""")
        assert palette == ['#211b18','#35d07f'], ('Actual Standard palette', palette)
        if name == 'desktop':
            # The prior rendered draft placed the fixed left sidebar over the access bar.
            assert page.evaluate("""() => {
              const nav=document.querySelector('.tabs').getBoundingClientRect();
              return Array.from(document.querySelectorAll('#cvBar > button')).filter(el=>el.getClientRects().length)
                .every(el=>el.getBoundingClientRect().left>=nav.right-1);
            }"""), 'Desktop access tools overlap the sidebar'
        else:
            assert page.evaluate("() => document.querySelector('#cvBar').getBoundingClientRect().height < 240"), 'Standard access tools consume too much mobile height'
        if os.environ.get('CHICA_CAPTURE_PREVIEW') == '1':
            from pathlib import Path
            Path('design-preview').mkdir(exist_ok=True)
            page.screenshot(path=f'design-preview/standard-{name}.png', animations='disabled')
        assert page.evaluate("document.body.scrollWidth <= innerWidth + 1"), "Rebranded shell overflow"
        assert 'CHICA /' in page.locator('#cBriefingTitle').inner_text()
        assert 'CHICA AUTOPILOT' in page.locator('#pAutopilot').inner_text()
        assert page.locator('[aria-label="Chica action desk"]').count() == 1
        assert page.locator('#osNet').inner_text() == '$0.00'
        assert page.locator('#osIntelNew').inner_text() == '1'
        assert page.locator('#osIntelSources').inner_text() == '1/3'
        for locator in ['#osHealth','#osIntelSummary','#discoveryMeta','#todayScanMeta']:
            assert '2 source warnings · 0 transport errors' in page.locator(locator).text_content(), locator
        assert 'Empty fixture RSS (empty / unparsed feed)' in page.locator('#discoveryErrors').text_content()
        assert 'Partial fixture API (partial response)' in page.locator('#discoveryErrors').text_content()
        assert 'Paused (not counted as healthy): Retired source fixture' in page.locator('#discoveryErrors').text_content()
        assert '1 stale reference' in page.locator('#discoveryMeta').text_content()
        assert '1 last-known source references' in page.locator('#discoveryRetained').text_content()
        assert page.locator('#discoveryRetained [data-add-discovery],#discoveryRetained [data-auto-sample]').count() == 0
        assert page.evaluate("!db.sampleRequests.some(x=>x.title==='Last known sample fixture')")
        assert page.evaluate("!discoveryData.items.some(x=>x.title==='Last known sample fixture')")
        assert '2 sample offers to review' in page.locator('#osFocusTitle').inner_text()
        assert 'Review sample offers' in page.locator('#pPlanList').inner_text()
        page.locator('#osFocusBtn').click()
        assert page.locator('#samples').is_visible()
        page.goto('http://127.0.0.1:8765/?view=samples', wait_until='networkidle')
        assert page.locator('#sampleSort').input_value() == 'ready'
        assert 'NeilMed' in page.locator('#sampleList article').first.inner_text()
        assert page.locator('#samples .photo-hero').count() == 0
        assert page.locator('#sampleList .sample-art').count() == 0
        assert page.locator('#sampleList article').filter(has_text='FREE KONG Toy for Dogs or Cats').locator('img').count() == 1
        photo = page.locator('#sampleList img[src="assets/sprite-20oz.png"]')
        photo.scroll_into_view_if_needed()
        assert photo.is_visible()
        page.wait_for_function("document.querySelector('#sampleList img[src=\"assets/sprite-20oz.png\"]').naturalWidth > 0")
        assert 'CC BY-SA 4.0' in page.locator('#sampleList').inner_text()
        neilmed = page.locator('#sampleList img[src="assets/neilmed-sinus-rinse.jpg"]')
        neilmed.scroll_into_view_if_needed()
        assert neilmed.is_visible()
        page.wait_for_function("document.querySelector('#sampleList img[src=\"assets/neilmed-sinus-rinse.jpg\"]').naturalWidth > 0")
        assert page.locator('#testingPrograms article').count() == 1
        assert page.locator('#testingPrograms a').get_attribute('href') == 'https://example.org/testing'
        assert page.evaluate("!db.sampleRequests.some(x=>x.title==='Official tester fixture')")
        page.locator('#sampleType').select_option('testing')
        assert page.locator('#testingPrograms article').count() == 1
        assert page.locator('#sampleList article').count() == 0
        page.locator('#sampleType').select_option('photos')
        assert page.locator('#testingPrograms article').count() == 0
        assert page.locator('#sampleList .sample-photo-card').count() == 3
        assert '3 with actual photos' in page.locator('#sampleMeta').inner_text()
        assert page.evaluate('document.body.scrollWidth <= innerWidth + 1'), 'Sample image overflow'
        kong = page.locator('#sampleList img[src="assets/kong-classic.jpg"]')
        kong.scroll_into_view_if_needed()
        page.wait_for_function("document.querySelector('#sampleList img[src=\"assets/kong-classic.jpg\"]').naturalWidth > 0")
        assert page.locator('#sampleList article').filter(has_text='FREE KONG Toy for Dogs or Cats').locator('[data-auto-sample]').count() == 0
        page.locator('#sampleRoute').select_option('direct')
        assert page.locator('#sampleList article').count() == 1
        assert 'Open official request page' in page.locator('#sampleList').inner_text()
        assert page.evaluate("autoEligibleSamples().map(x=>x.title).join(',')") == 'FREE NeilMed Sinus Rinse Kit or NasaFlo Neti Pot'
        page.locator('#sampleRoute').select_option('free-delivery')
        assert page.locator('#sampleList article').count() == 0
        page.locator('#sampleRoute').select_option('all')
        page.locator('#sampleList article').filter(has_text='FREE 20oz Sprite').locator('[data-auto-sample]').check()
        page.locator('#autoSamplePanel [data-auto-run="sample"]').click()
        assert page.locator('#autoTermsUrl').input_value() == ''
        assert page.locator('[data-auto-confirm]').is_disabled()
        page.locator('#autoTermsUrl').fill('https://www.freeflys.com/free-samples/free-20oz-sprite/')
        for check in page.locator('[data-auto-review-check]').all():
            check.check()
        assert page.locator('#osRulesConfirmed').is_disabled()
        page.locator('#autoTermsUrl').fill('https://brand.example.org/offer')
        assert page.locator('#osRulesConfirmed').is_enabled()
        # Revoke cost eligibility after the user reviewed; cannot record a claim.
        page.evaluate("db.sampleRequests.find(x=>x.title==='FREE 20oz Sprite').cost='fee'")
        page.locator('#osRulesConfirmed').click()
        assert page.locator('[data-auto-confirm]').is_disabled()
        assert page.evaluate("db.autoRun.log.filter(x=>x.action==='done').length") == 0
        page.evaluate("db.sampleRequests.find(x=>x.title==='FREE 20oz Sprite').cost='unknown'")
        page.locator('#autoRunDialog > .dialoghead [data-auto-close]').click()
        page.locator('#sampleList article').filter(has_text='FREE 20oz Sprite').locator('[data-auto-sample]').uncheck()
        # Restore synthetic test state; explicit opt-out tested separately.
        page.evaluate("delete db.autoRun.optOuts[autoKey('sample',db.sampleRequests.find(x=>x.title==='FREE 20oz Sprite').url)];save()")
        # Bulk form helper: real DOM inputs on a synthetic HTTPS sample page.
        assert page.locator('#copySampleProfileJson').inner_text() == 'Copy all form answers'
        helper = page.evaluate('wbFormHelper.toString()')
        sample_bundle = page.evaluate("""wbContactPayload({name:'Alex Example',email:'alex@example.test',phone:'5551234567',address:'100 Test Street',city:'Test City',state:'TX',zip:'01234',interests:'coffee',password:'never-copy'})""")
        assert 'never-copy' not in sample_bundle
        assert 'winnerbot.contact.v1' in sample_bundle
        assert page.evaluate("wbContactPayload({password:'never-copy'})") == ''
        fallback = []
        def capture_fallback(dialog):
            fallback.append((dialog.type, dialog.default_value))
            dialog.dismiss()
        page.once('dialog', capture_fallback)
        page.evaluate("""async () => {
            const proto = Object.getPrototypeOf(navigator.clipboard);
            const original = proto.writeText;
            proto.writeText = async () => {throw new Error('Denied fixture')};
            try {await wbCopyContact({email:'synthetic@example.test'})}
            finally {proto.writeText = original}
        }""")
        assert fallback and fallback[0][0] == 'prompt'
        assert json.loads(fallback[0][1])['values']['email'] == 'synthetic@example.test'

        form_markup = """<!doctype html><html><body>
        <form id="sample" onsubmit="window.submitted=true;return false">
        <label>First name<input name="first_name" autocomplete="given-name"></label>
        <label>Last name<input name="last_name" autocomplete="family-name"></label>
        <label>Email<input type="email" autocomplete="email"></label>
        <label>Phone<input type="tel" autocomplete="tel"></label>
        <label>Street address<input autocomplete="street-address"></label>
        <label>City<input autocomplete="address-level2"></label>
        <label>State<select autocomplete="address-level1"><option value="">Choose</option><option value="Texas">Texas</option></select></label>
        <label>ZIP<input autocomplete="postal-code"></label>
        <label>Interests<textarea name="interests"></textarea></label>
        <label>Full name<input id="already" value="Existing"></label>
        <label>Birth date<input id="birth" autocomplete="bday"></label>
        <input type="hidden" id="hidden" name="email">
        <fieldset disabled><label>Email<input type="email" id="disabled"></label></fieldset>
        <div style="opacity:0"><label>Phone<input type="tel" id="invisible"></label></div>
        <label>ZIP<input autocomplete="postal-code" readonly id="readonly"></label>
        <label><input type="checkbox" id="consent">Consent</label>
        <label>Security code<input id="otp" autocomplete="one-time-code"></label>
        <button type="submit">Submit</button></form>
        <form id="signup"><label>Email<input type="email" id="other"></label></form>
        <form id="payment"><label>Card number<input autocomplete="cc-number" id="card"></label><label>Email<input type="email" id="checkout-email"></label></form>
        </body></html>"""
        context.route('https://sample.example.test/form', lambda route: route.fulfill(status=200,content_type='text/html',body=form_markup))
        helper_page = context.new_page()
        helper_page.goto('https://sample.example.test/form',wait_until='domcontentloaded')
        messages = []
        def handle_form_dialog(dialog):
            messages.append(dialog.message)
            dialog.accept()
        helper_page.on('dialog',handle_form_dialog)
        helper_page.evaluate("async ([source,payload]) => {await (0,eval)('('+source+')')(payload)}",[helper,sample_bundle])
        assert any('More than one form matches' in m for m in messages)
        assert helper_page.locator('#sample input[autocomplete="email"]').input_value() == ''
        helper_page.locator('#sample input[autocomplete="email"]').focus()
        helper_page.evaluate("async ([source,payload]) => {await (0,eval)('('+source+')')(payload)}",[helper,sample_bundle])
        assert sum('Fill 9 empty contact field(s)?' in m for m in messages) == 1, messages
        assert helper_page.locator('[autocomplete="given-name"]').input_value() == 'Alex'
        assert helper_page.locator('[autocomplete="family-name"]').input_value() == 'Example'
        assert helper_page.locator('#sample input[autocomplete="email"]').input_value() == 'alex@example.test'
        assert helper_page.locator('[autocomplete="tel"]').input_value() == '5551234567'
        assert helper_page.locator('[autocomplete="street-address"]').input_value() == '100 Test Street'
        assert helper_page.locator('[autocomplete="address-level2"]').input_value() == 'Test City'
        assert helper_page.locator('select').input_value() == 'Texas'
        assert helper_page.locator('#sample [autocomplete="postal-code"]:not([readonly])').input_value() == '01234'
        assert helper_page.locator('textarea').input_value() == 'coffee'
        assert helper_page.locator('#already').input_value() == 'Existing'
        for field in ['#birth','#hidden','#otp','#other','#card','#checkout-email','#disabled','#invisible','#readonly']:
            assert helper_page.locator(field).input_value() == '', field
        assert not helper_page.locator('#consent').is_checked()
        assert helper_page.evaluate('!window.submitted')
        helper_page.close()
        page.goto('http://127.0.0.1:8765/?view=sweepstakes', wait_until='networkidle')
        assert page.locator('#sweepstakes .photo-hero').is_visible()
        assert '3 listings · 1 direct entry link · 1 official manual method · 1 unresolved · 0 reference directories · 0 expired' in page.locator('#sweepMeta').inner_text()
        assert page.locator('#sweepList .sweep-enter').count() == 1
        assert page.locator('#sweepList .sweep-enter').get_attribute('href') == 'https://example.org/sponsor/entry'
        assert 'Direct entry not located' in page.locator('#sweepList').inner_text()
        page.locator('#sweepLinks').select_option('rules')
        assert page.locator('#sweepList article').count() == 1
        assert 'manual email entry' in page.locator('#sweepList').inner_text()
        assert page.locator('#sweepList .sweep-enter').count() == 0
        assert page.locator('#sweepList [data-auto-sweep]').count() == 0
        assert page.locator('#sweepList a[href="https://example.org/manual-rules"]').count() == 1
        page.locator('#sweepLinks').select_option('direct')
        assert page.locator('#sweepList article').count() == 1
        assert page.locator('#sweepList a[href="https://example.org/sponsor/rules"]').count() == 1
        assert page.locator('#sweepList a[href="https://www.infinitesweeps.com/sweepstake/999-test.html"]').count() == 1
        page.locator('#sweepList [data-auto-sweep]').check()
        page.locator('#autoSweepPanel [data-auto-run="sweep"]').click()
        assert page.locator('#autoRunDialog .sweep-enter').get_attribute('href') == 'https://example.org/sponsor/entry'
        # Review-only: no contact tools or local completion before three distinct attestations.
        assert page.locator('#autoTermsUrl').input_value() == 'https://example.org/sponsor/rules'
        assert page.locator('[data-auto-confirm]').is_disabled()
        assert page.locator('#osRulesConfirmed').is_disabled()
        assert not page.locator('#autoReadyTools').is_visible()
        for check in page.locator('[data-auto-review-check]').all():
            check.check()
        assert page.locator('#osRulesConfirmed').is_enabled()
        assert page.locator('[data-auto-confirm]').is_disabled()
        page.locator('#osRulesConfirmed').check()
        assert page.locator('[data-auto-confirm]').is_enabled()
        # A changed source during an open dialog invalidates the review; no log.
        page.evaluate("discoveryData.items.find(x=>x.id==='sweep-direct').summary='Changed fixture terms'")
        page.locator('[data-auto-confirm]').click()
        assert page.locator('[data-auto-confirm]').is_disabled()
        assert page.evaluate("db.autoRun.log.filter(x=>x.action==='done').length") == 0
        for check in page.locator('[data-auto-review-check]').all():
            check.check()
        page.locator('#osRulesConfirmed').check()
        page.locator('#autoReference').fill('TEST-ENTRY-001')
        page.locator('#autoFollowDate').fill(datetime.now().date().isoformat())
        page.locator('[data-auto-confirm]').click()
        # Only synthetic local confirmation; no external action.
        assert 'Confirmed: 1' in page.locator('#autoRunBody').inner_text()
        assert page.evaluate("db.autoRun.log.filter(x=>x.action==='done'&&x.reviewedByUser&&x.requiredCost===0).length") == 1
        page.locator('#autoRunDialog > .dialoghead [data-auto-close]').click()
        assert page.evaluate("db.autoRun.log.find(x=>x.action==='done').reference") == 'TEST-ENTRY-001'
        assert page.evaluate("db.victoria.cases.some(c=>c.reference==='TEST-ENTRY-001'&&c.guidedId===db.autoRun.log.find(x=>x.action==='done').id)")
        page.locator('#sweepList [data-auto-sweep]').uncheck()
        page.locator('#sweepList [data-auto-sweep]').check()
        assert page.locator('#autoSweepPanel [data-auto-run="sweep"]').count() == 0
        page.reload(wait_until='networkidle')
        page.locator('#sweepLinks').select_option('direct')
        assert page.locator('#autoSweepPanel [data-auto-run="sweep"]').count() == 0
        assert page.evaluate("Object.keys(db.autoRun.completed).length") >= 2
        assert page.evaluate("db.victoria.cases.some(c=>c.reference==='TEST-ENTRY-001')")
        # Close only the synthetic linked follow-up; no receipt/value recorded.
        page.evaluate("vGoRecovery()")
        assert 'TEST-ENTRY-001' in page.locator('#vRecoveryList').inner_text()
        page.once('dialog',lambda d:d.accept())
        page.locator('#vRecoveryList article').filter(has_text='Sponsor campaign test').locator('[data-v-case-close]').click()
        assert page.evaluate("db.wins.length") == 0
        page.evaluate("tab('sweepstakes')")
        page.locator('#sweepLinks').select_option('direct')
        page.locator('#sweepList [data-auto-sweep]').uncheck()
        page.locator('#sweepLinks').select_option('unresolved')
        page.locator('#sweepList [data-auto-sweep]').check()
        page.locator('#autoSweepPanel [data-auto-run="sweep"]').click()
        assert 'Direct sponsor destination not located' in page.locator('#autoReviewState').inner_text()
        assert page.locator('[data-auto-confirm]').is_disabled()
        page.locator('[data-auto-stop]').click()
        assert 'Stopped: 1' in page.locator('#autoRunBody').inner_text()
        page.locator('#autoRunDialog > .dialoghead [data-auto-close]').click()
        assert page.evaluate("Object.keys(db.autoRun.optOuts).some(x=>x.includes('998-test'))")
        assert page.evaluate("db.autoRun.log.filter(x=>x.action==='done').length") == 1
        assert page.evaluate('document.body.scrollWidth <= innerWidth + 1'), 'Sweep link overflow'
        page.goto('http://127.0.0.1:8765/?view=today', wait_until='networkidle')
        # Opportunity Stacks use separate current leads and explicit compatibility review.
        page.locator('#kOpen').click()
        assert page.locator('#kDialog').is_visible()
        page.locator('#kBuild').click()
        assert page.locator('#kPlan .k-step').count() == 2
        assert page.locator('#kReview').is_disabled()
        page.locator('#kPlan [data-k-check="0"]').check()
        page.locator('#kPlan [data-k-check="1"]').check()
        assert page.locator('#kReview').is_enabled()
        page.locator('#kReview').check()
        assert 'Compatibility reviewed by you' in page.locator('#kReviewNote').inner_text()
        page.locator('#kDialog [data-close]').click()
        page.goto('http://127.0.0.1:8765/?view=today', wait_until='networkidle')
        assert page.locator('#kProgress').inner_text() == '2/2 reviewed'
        assert page.evaluate("JSON.parse(localStorage.getItem('fve-v1')).stack.review === true")
        page.locator('#osIntelReview').click()
        assert page.locator('#discoveries').is_visible()
        assert page.locator('#discoveryChange').input_value() == 'fresh'
        assert 'New example opportunity' in page.locator('#discoveryList').inner_text()
        assert 'Old example opportunity' not in page.locator('#discoveryList').inner_text()
        # Region choice is independent of mailing address and persists locally.
        page.locator('#nationState').select_option('CA')
        assert page.locator('#nationLabel').inner_text() == 'California'
        page.locator('#nationState').select_option('national')
        assert 'New example opportunity' not in page.locator('#discoveryList').inner_text()
        page.locator('#nationState').select_option('CA')
        page.goto('http://127.0.0.1:8765/', wait_until='networkidle')
        assert page.locator('#nationTodayLabel').inner_text() == 'California'
        page.locator('#nationToday').click()
        assert page.locator('#nationState').input_value() == 'CA'
        assert page.evaluate("!JSON.parse(localStorage.getItem('fve-v1')).sampleProfile.state")
        assert page.evaluate('document.body.scrollWidth <= innerWidth + 1'), 'Nationwide panel horizontal overflow'
        page.locator('#nationState').select_option('')
        page.goto('http://127.0.0.1:8765/', wait_until='networkidle')
        assert page.evaluate('document.body.scrollWidth <= innerWidth + 1'), 'Horizontal overflow'
        # Personal Radar rules stay private, remember reviewed results and surface changed terms.
        page.locator('#rTodayOpen').click()
        assert page.locator('#rDialog').is_visible()
        page.locator('#rName').fill('My example watch')
        page.locator('#rType').select_option('all')
        page.locator('#rQuery').fill('example opportunity')
        page.locator('#rSave').click()
        assert page.locator('#rResults .r-entry').count() == 2
        assert page.locator('#rDialog').evaluate('(el) => el.scrollWidth <= el.clientWidth + 1'), 'Radar dialog horizontal overflow'
        assert page.locator('#rTodayNew').inner_text() == '2'
        assert '2 watch matches to review' in page.locator('#osFocusTitle').text_content()
        page.locator('#rMarkAll').click()
        assert page.locator('#rTodayNew').inner_text() == '0'
        page.locator('#rShowAll').click()
        assert page.locator('#rResults .r-entry').count() == 2
        page.locator('#rDialog [data-close]').click()
        page.reload(wait_until='networkidle')
        assert page.locator('#rTodayNew').inner_text() == '0'
        assert page.locator('#rTodayWatches').inner_text() == '1'
        report['items'][0]['summary'] = 'Updated example terms'
        page.reload(wait_until='networkidle')
        assert page.locator('#rTodayNew').inner_text() == '1'
        page.locator('#cAlertsBtn').click()
        page.locator('#cAlertList [data-c-alert]').filter(has_text='My example watch: 1 unreviewed match').click()
        assert page.locator('#rDialog').is_visible()
        assert page.locator('#rResults .r-entry').count() == 1
        assert 'New example opportunity' in page.locator('#rResults').inner_text()
        page.locator('#rResults [data-r-review]').click()
        assert page.locator('#rTodayNew').inner_text() == '0'
        page.locator('#rDialog [data-close]').click()
        assert page.evaluate('document.body.scrollWidth <= innerWidth + 1'), 'Radar horizontal overflow'
        page.locator('#osMissionEdit').click()
        page.locator('#osGoalName').fill('Utilities')
        page.locator('#osGoalTarget').fill('250')
        page.locator('#osMissionForm button[type=submit]').click()
        assert page.locator('#osMissionTitle').inner_text() == 'Utilities'
        page.reload(wait_until='networkidle')
        assert page.locator('#osMissionTitle').inner_text() == 'Utilities'
        page.locator('#osMatrix summary').click()
        page.locator('[data-matrix=urgent]').click()
        assert 'No saved opportunities' in page.locator('#osMatrixList').inner_text()
        page.locator('.os-settings').click()
        assert page.locator('#settings').is_visible()
        page.locator('#osHelpToggle').click()
        assert page.locator('#helpToggle').get_attribute('aria-pressed') == 'false'
        page.goto('http://127.0.0.1:8765/?view=queue', wait_until='networkidle')
        assert page.locator('#queue').is_visible()
        # A personally completed action, followed by its single realized receipt.
        page.locator('#vNewCase').click()
        page.locator('#vCaseTitle').fill('Test recovery')
        page.locator('#vCaseExpected').fill('95')
        page.locator('#vCaseReference').fill('TEST-RECOVERY-001')
        page.locator('#vCaseFollow').fill(datetime.now().date().isoformat())
        page.locator('#vCaseConfirmed').check()
        page.locator('#vCaseForm button[type=submit]').click()
        assert 'Test recovery' in page.locator('#vRecoveryList').inner_text()
        assert 'Follow-up due' in page.locator('#vRecoveryList').inner_text()
        page.locator('[data-v-case-receive]').click()
        page.locator('#winCash').fill('75')
        page.locator('#vReceiptRef').fill('TEST-RECEIPT-001')
        page.locator('#winForm button.primary').click()
        page.locator('[data-v-recovery=resolved]').click()
        assert 'Received · ledger' in page.locator('#vRecoveryList').inner_text()
        assert '$75.00' in page.locator('#vLearning').inner_text()
        page.reload(wait_until='networkidle')
        page.locator('[data-v-recovery=resolved]').click()
        assert 'Received · ledger' in page.locator('#vRecoveryList').inner_text()
        assert page.evaluate("JSON.parse(localStorage.getItem('fve-v1')).wins.length") == 1
        assert page.evaluate("JSON.parse(localStorage.getItem('fve-v1')).wins[0].recoveryId")
        assert 'TEST-RECEIPT-001' in page.locator('#vRecoveryList').inner_text()
        # Seed safe, blocked and urgent decisions through the existing local data store.
        page.evaluate("""() => {const d=JSON.parse(localStorage.getItem('fve-v1'));const base={id:'safe',title:'Safe test',status:'pending',category:'Recovery',url:'https://example.org/test',cost:0,prob:50,cash:100,time:15};d.opportunities=[base,{...base,id:'fee',title:'Fee test',cost:10}];localStorage.setItem('fve-v1',JSON.stringify(d))}""")
        page.reload(wait_until='networkidle')
        assert 'Safe test' in page.locator('#queueList').inner_text()
        assert 'Fee test' not in page.locator('#queueList').inner_text()
        page.locator('[data-v-snooze=safe]').click()
        page.locator('[data-v-filter=later]').click()
        assert 'Safe test' in page.locator('#queueList').inner_text()
        page.locator('[data-v-unsnooze=safe]').click()
        page.locator('[data-v-filter=check]').click()
        assert 'Cost is not confirmed as $0' in page.locator('#queueList').inner_text()
        assert page.locator('#queueList [data-approve]').count() == 0
        page.locator('[data-v-filter=ready]').click()
        page.once('dialog', lambda d: d.accept())
        page.locator('#queueList [data-approve=safe]').click()
        assert page.evaluate("JSON.parse(localStorage.getItem('fve-v1')).opportunities[0].status") == 'approved'
        assert page.evaluate('document.body.scrollWidth <= innerWidth + 1'), 'Actions horizontal overflow'
        # Autopilot prioritizes an overdue follow-up within a strict budget.
        page.evaluate("""() => {const d=JSON.parse(localStorage.getItem('fve-v1'));const today=new Date();const date=n=>{const x=new Date(today);x.setDate(x.getDate()+n);return x.toISOString().slice(0,10)};d.victoria.cases.push({id:'overdue',title:'Overdue reimbursement test',category:'Recovery',submitted:date(-3),follow:date(-1),expected:60,notes:'Test only',closed:false});localStorage.setItem('fve-v1',JSON.stringify(d))}""")
        page.goto('http://127.0.0.1:8765/?view=today', wait_until='networkidle')
        page.locator('#pBudget').select_option('10')
        assert page.locator('#pOverdue').inner_text() == '1'
        assert page.locator('#pPotential').inner_text() == '$60.00'
        assert page.locator('#pPlanList [data-p-start]').count() == 1
        assert 'Overdue reimbursement test' in page.locator('#pPlanList').inner_text()
        page.locator('#pPlanList [data-p-start="follow:overdue"]').click()
        assert page.locator('#queue').is_visible()
        page.goto('http://127.0.0.1:8765/?view=today', wait_until='networkidle')
        assert page.locator('#pActive').is_visible()
        assert page.locator('#pActiveName').inner_text() == 'Overdue reimbursement test'
        page.locator('#pFinish').click()
        page.locator('#pLogMinutes').fill('8')
        page.locator('#pLogForm button[type=submit]').click()
        assert page.locator('#pTimeSpent').inner_text() == '8 min logged'
        assert page.locator('#pTimeRemaining').inner_text() == '2 min left'
        assert page.locator('#pPlanList [data-p-start]').count() == 0
        page.locator('#pRecoveryBtn').click()
        page.locator('#vRecoveryList [data-v-case-receive=overdue]').click()
        page.locator('#winCash').fill('60')
        page.locator('#winForm button.primary').click()
        page.goto('http://127.0.0.1:8765/?view=today', wait_until='networkidle')
        assert page.locator('#pOverdue').inner_text() == '0'
        page.locator('#pWeekly summary').click()
        assert page.locator('#pWeekTime').inner_text() == '8 min'
        assert '$450.00/h' in page.locator('#pWeekRows').inner_text()
        assert '1 of 3' in page.locator('#pWeekCoverage').inner_text()  # includes synthetic closed guided follow-up
        assert page.evaluate('document.body.scrollWidth <= innerWidth + 1'), 'Autopilot horizontal overflow'
        # Quick capture keeps a local screenshot and promotes only an unverified candidate.
        page.locator('#cCaptureBtn').click()
        page.locator('#cCaptureTitle').fill('Veteran refund capture test')
        page.locator('#cCaptureNotes').fill('Review https://example.org/demo-refund')
        assert page.locator('#cCaptureUrl').input_value() == 'https://example.org/demo-refund'
        png = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aX1sAAAAASUVORK5CYII=')
        page.locator('#cCaptureImage').set_input_files({'name':'test.png','mimeType':'image/png','buffer':png})
        page.wait_for_function("document.getElementById('cCaptureImageStatus').textContent.includes('Thumbnail ready')")
        page.locator('#cCaptureSave').click()
        assert 'Veteran refund capture test' in page.locator('#cCaptureList').inner_text()
        assert page.locator('#cCaptureList .c-thumb').count() == 1
        assert page.evaluate("JSON.parse(localStorage.getItem('fve-v1')).command.captures[0].image.startsWith('data:image/jpeg;base64,')")
        page.locator('#cCaptureList [data-c-promote]').click()
        assert page.evaluate("JSON.parse(localStorage.getItem('fve-v1')).opportunities.at(-1).cost === ''")
        assert page.evaluate("JSON.parse(localStorage.getItem('fve-v1')).opportunities.at(-1).status === 'candidate'")
        page.locator('#cCaptureDialog [data-close]').click()
        page.locator('#cSearchBtn').click()
        page.locator('#cQuery').fill('veteran refund capture')
        page.locator('#cScope').select_option('saved')
        assert page.locator('#cSearchList [data-c-result]').count() == 1
        page.locator('#cSearchList [data-c-result]').click()
        assert page.locator('#detailDialog').is_visible()
        assert page.locator('#detailTitle').inner_text() == 'Veteran refund capture test'
        assert page.get_by_role('button', name='View original capture').is_visible()
        page.locator('#detailDialog [data-close]').first.click()
        page.locator('#cAlertsBtn').click()
        assert page.locator('#cAlertList [data-c-alert]').count() > 0
        page.locator('#cReadAll').click()
        assert page.locator('#cReadAll').is_disabled()
        page.locator('#cAlertDialog [data-close]').click()
        assert page.locator('#cAlertBadge').is_hidden()
        # Real browser-native encryption roundtrip and authentication failure.
        crypto_result = page.evaluate("""async () => {const v=window.WinnerCommand;const data={title:'private 例',count:3};const pass='test-only-long-passphrase';const box=await v.encrypt(data,pass);const result=await v.decrypt(box,pass);let rejected=false;try{await v.decrypt(box,'wrong-test-passphrase')}catch(e){rejected=true}return {ok:result.title===data.title&&result.count===3,hidden:!JSON.stringify(box).includes(data.title),rejected}}""")
        assert crypto_result == {'ok':True,'hidden':True,'rejected':True}
        page.locator('.os-settings').click()
        page.locator('#cVaultExport').click()
        page.locator('#cVaultPass').fill('browser-test-passphrase')
        page.locator('#cVaultConfirm').fill('browser-test-passphrase')
        with page.expect_download() as download_info:
            page.locator('#cVaultSubmit').click()
        downloaded = download_info.value
        path = downloaded.path()
        raw = path.read_text()
        assert 'Veteran refund capture test' not in raw
        assert json.loads(raw)['format'] == 'winner-vault-v1'
        page.wait_for_function("!document.getElementById('cVaultDialog').open")
        page.evaluate("""() => {const d=JSON.parse(localStorage.getItem('fve-v1'));d.command.captures=[];d.radar={watches:[]};d.autoRun.completed={};d.autoRun.log=[];d.victoria.cases=[];d.wins=[];localStorage.setItem('fve-v1',JSON.stringify(d))}""")
        page.goto('http://127.0.0.1:8765/?view=settings', wait_until='networkidle')
        page.locator('#cVaultImport').click()
        page.locator('#cVaultFile').set_input_files(str(path))
        page.locator('#cVaultPass').fill('browser-test-passphrase')
        page.once('dialog', lambda d: d.accept())
        page.locator('#cVaultSubmit').click()
        page.wait_for_function("!document.getElementById('cVaultDialog').open")
        assert page.evaluate("JSON.parse(localStorage.getItem('fve-v1')).command.captures[0].title") == 'Veteran refund capture test'
        assert page.evaluate("JSON.parse(localStorage.getItem('fve-v1')).radar.watches[0].name") == 'My example watch'
        assert page.evaluate("JSON.parse(localStorage.getItem('fve-v1')).radar.watches[0].seen.length") == 3
        assert page.evaluate("JSON.parse(localStorage.getItem('fve-v1')).stack.rows.length") == 2
        assert page.evaluate("JSON.parse(localStorage.getItem('fve-v1')).autoRun.log.some(x=>x.reference==='TEST-ENTRY-001')")
        assert page.evaluate("Object.keys(JSON.parse(localStorage.getItem('fve-v1')).autoRun.completed).length") >= 2
        assert page.evaluate("JSON.parse(localStorage.getItem('fve-v1')).victoria.cases.some(c=>c.guidedId&&c.reference==='TEST-ENTRY-001'&&c.closed)")
        assert page.evaluate("JSON.parse(localStorage.getItem('fve-v1')).wins.some(w=>w.receiptReference==='TEST-RECEIPT-001')")
        page.goto('http://127.0.0.1:8765/?view=today', wait_until='networkidle')
        page.locator('#rTodayOpen').click()
        page.locator('#rShowAll').click()
        page.locator('#rResults [data-r-add]').first.click()
        assert page.evaluate("JSON.parse(localStorage.getItem('fve-v1')).opportunities.at(-1).cost === ''")
        assert page.evaluate("JSON.parse(localStorage.getItem('fve-v1')).opportunities.at(-1).status === 'candidate'")
        page.locator('#rDialog [data-close]').click()
        assert page.evaluate('document.body.scrollWidth <= innerWidth + 1'), 'Command center horizontal overflow'
        assert not errors, errors
        print(name, 'passed navigation, mission, recovery, Autopilot, capture, search, notifications and encrypted backups')
        context.close()
    for width in [320, 390, 1440]:
        context = browser.new_context(viewport={'width':width,'height':900}, service_workers='block')
        context.route('**/data/discoveries.json*', lambda route: route.fulfill(status=200, content_type='application/json', body=json.dumps(report)))
        page = context.new_page()
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.goto('http://127.0.0.1:8765/', wait_until='networkidle')
        page.locator('#cvDialog').wait_for(state='visible')
        assert page.locator('#cvChoice').is_visible()
        assert page.locator('#cvSetup').is_hidden()
        assert page.locator('#cvClose').is_hidden()
        # Closing an unchosen first-run prompt or unsaved setup must never silently set a preference.
        page.keyboard.press('Escape')
        assert page.locator('#cvDialog').is_hidden()
        assert page.evaluate("localStorage.getItem('chica.clearview.v1')") is None
        page.reload(wait_until='networkidle')
        page.locator('#cvDialog').wait_for(state='visible')
        page.locator('#cvChooseClear').click()
        assert page.locator('#cvHeading').inner_text() == 'Make ClearView yours'
        assert page.locator('#cvClose').is_hidden()
        page.locator('#cvColor').select_option('yellowlight')
        page.keyboard.press('Escape')
        assert page.locator('#cvDialog').is_hidden()
        assert not page.locator('html').evaluate("(e)=>e.classList.contains('cv')")
        assert page.evaluate("localStorage.getItem('chica.clearview.v1')") is None
        page.locator('#cvOpen').click()
        page.locator('#cvChooseClear').click()
        assert page.locator('#cvSetup').is_visible()
        assert page.locator('#cvChoice').is_hidden()
        page.locator('#cvColor').select_option('yellow')
        page.locator('#cvSize').select_option('40')
        page.locator('#cvOne').check()
        before = page.evaluate("localStorage.getItem('fve-v1')")
        page.locator('#cvSave').click()
        assert page.locator('html').evaluate("(e)=>e.classList.contains('cv')")
        assert page.locator('#cvGuide').is_visible()
        assert page.locator('#cvStep').inner_text() == 'Step 1 of 6'
        assert page.locator('#cvTitle').evaluate("(e)=>document.activeElement===e")
        page.locator('#cvSkip').click()
        assert page.locator('#cvDialog').is_hidden()
        assert page.locator('#cvFirstMove').is_visible()
        if width <= 390:
            assert page.evaluate("""() => {
              const search=document.querySelector('#cSearchBtn').getBoundingClientRect();
              const capture=document.querySelector('#cCaptureBtn').getBoundingClientRect();
              return search.width>innerWidth*0.70 && capture.width>innerWidth*0.70 && capture.top>=search.bottom-1;
            }"""), 'ClearView large text actions must stack on phones'
        if width == 390 and os.environ.get('CHICA_CAPTURE_PREVIEW') == '1':
            from pathlib import Path
            Path('design-preview').mkdir(exist_ok=True)
            page.screenshot(path='design-preview/clearview-mobile.png', animations='disabled')
        assert page.evaluate("JSON.parse(localStorage.getItem('chica.clearview.v1')).guide") == 'skipped'
        assert page.evaluate("localStorage.getItem('fve-v1')") == before
        page.locator('#cvFirstSweep').click()
        assert page.locator('#sweepstakes').is_visible()
        assert page.locator('#cvFirstMove').is_hidden()
        assert page.evaluate("localStorage.getItem('fve-v1')") == before
        page.locator('#cvNav').select_option('today')
        # There are two metrics groups (dashboard and sample tracker). Neither should be visible on ClearView Today.
        assert page.locator('section.metrics').count() == 1
        assert page.locator('section.metrics').is_hidden()
        assert page.locator('.metrics:visible').count() == 0
        assert page.locator('#board').is_hidden()
        assert page.locator('#cvNav').is_visible()
        for view in ['today','board','discoveries','samples','queue','wins','settings']:
            page.locator('#cvNav').select_option(view)
            assert page.locator('#'+view).is_visible(), view
            assert page.locator('#cvDialog').is_hidden()
        page.locator('#cvNav').select_option('samples')
        cards = page.locator('#sampleList article')
        if cards.count()>1:
            assert page.locator('#sampleList article:visible').count()==1
            page.get_by_role('button', name='Next offer', exact=True).click()
            assert page.locator('#sampleList article:visible').count()==1
        page.locator('#cvTour').click()
        assert page.locator('#cvShot').is_visible()
        page.wait_for_function("document.getElementById('cvShot').naturalWidth > 0")
        page.locator('#cvNext').click()
        assert 'source records' in page.locator('#cvText').inner_text()
        assert 'verified opportunities' in page.locator('#cvText').inner_text()
        page.locator('#cvNext').click()
        page.locator('#cvNext').click()
        assert 'Skip known fees' in page.locator('#cvText').inner_text()
        assert 'unknown, unclear or unrecognized' in page.locator('#cvText').inner_text()
        page.locator('#cvNext').click()
        page.locator('#cvNext').click()
        assert page.locator('#cvTitle').inner_text() == 'Wins ledger'
        page.locator('#cvNext').click()
        assert page.evaluate("JSON.parse(localStorage.getItem('chica.clearview.v1')).guide") == 'done'
        before = page.evaluate("localStorage.getItem('fve-v1')")
        page.locator('#cvVoice').click()
        page.locator('#cvCommand').select_option(label='Find free stuff')
        page.locator('#cvRun').click()
        assert page.locator('#samples').is_visible()
        assert page.evaluate("localStorage.getItem('fve-v1')")==before
        page.reload(wait_until='networkidle')
        assert page.locator('html').get_attribute('data-cv-color')=='yellow'
        assert page.locator('#cvDialog').is_hidden()
        page.locator('#cvNav').select_option('settings')
        page.locator('#cvDisplaySetup').click()
        page.locator('#cvColor').select_option('yellowlight')
        page.locator('#cvClose').click()
        assert page.locator('html').get_attribute('data-cv-color')=='yellow'
        assert page.evaluate("JSON.parse(localStorage.getItem('chica.clearview.v1')).color") == 'yellow'
        page.locator('#cvOpen').click()
        page.locator('#cvChooseStandard').click()
        assert not page.locator('html').evaluate("(e)=>e.classList.contains('cv')")
        assert not errors, errors
        print('ClearView',width,'onboarding, navigation, tour, screenshot, paging, voice fallback and persistence passed')
        context.close()
    # CC-004: verify the actual integrated cards with separate synthetic source evidence.
    fixture = json.loads(json.dumps(report))
    for item in fixture['items']:
        if item['id'] == 'neilmed-example':
            item['evidence'] = {'schemaVersion':1,'sourceKind':'third-party-listing','costState':'source-reports-free-item','costCheckedOn':item['sampleCheckedOn'],'deadlineState':'not-reported'}
    fixture_day = fixture['generatedAt'][:10]
    fixture['items'] += [
        {'title':'CC Fee alert','url':'https://example.org/fee-alert','category':'Grant','status':'listed','source':'Example public feed','shippingCost':'5 USD','evidence':{'schemaVersion':1,'sourceKind':'unclassified-listing','costState':'known-fee','deadlineState':'not-reported'}},
        {'title':'CC Future date','url':'https://example.org/future-date','category':'Grant','status':'listed','source':'Example public feed','closeDate':'2030-01-15','evidence':{'schemaVersion':1,'sourceKind':'unclassified-listing','costState':'unknown','deadlineState':'date-reported','deadline':'2030-01-15'}},
        {'title':'CC Expired date','url':'https://example.org/expired-date','category':'Grant','status':'listed','source':'Example public feed','closeDate':'2020-01-01','evidence':{'schemaVersion':1,'sourceKind':'unclassified-listing','costState':'unknown','deadlineState':'expired','deadline':'2020-01-01'}},
        {'title':'CC Unsupported','url':'https://example.org/unsupported','category':'Grant','status':'listed','source':'Example public feed','evidence':{'schemaVersion':99,'costState':'source-reports-free-item','userVerificationState':'verified-by-user'}},
        {'title':'CC Missing date','url':'https://example.org/no-date','category':'Grant','status':'listed','source':'Example public feed','evidence':{'schemaVersion':1,'sourceKind':'unclassified-listing','costState':'unknown','deadlineState':'not-reported'}},
        {'title':'CC Conflicting dates','url':'https://example.org/conflicting','category':'Grant','status':'listed','source':'Example public feed','closeDate':'2030-01-15','sampleOfferDeadline':'2030-01-16','evidence':{'schemaVersion':1,'sourceKind':'unclassified-listing','costState':'unknown','deadlineState':'conflicting'}},
        {'title':'CC Free delivery sample','url':'https://example.org/free-delivery','category':'Free sample — official offer review required','status':'listed','source':'TrySpree by-mail sample listing','sampleRoute':'direct','sampleOfferUrl':'https://brand.example.org/request-delivery','sampleEvidenceUrl':'https://brand.example.org/delivery-terms','sampleEvidenceType':'official','sampleCheckedOn':fixture_day,'sampleCostEvidence':'free-delivery','evidence':{'schemaVersion':1,'sourceKind':'third-party-listing','costState':'source-reports-free-delivery','costCheckedOn':fixture_day,'deadlineState':'not-reported'}},
    ]
    fixture['items'] += [
        {'id':'cc-t05-expired-sample','title':'CC Expired sample import','url':'https://example.org/expired-sample','category':'Free sample — official offer review required','status':'listed','source':'TrySpree by-mail sample listing','dateState':'none','closeDate':'','sampleOfferDeadline':'2020-01-01','evidence':{'schemaVersion':1,'sourceKind':'third-party-listing','costState':'unknown','deadlineState':'expired','deadline':'2020-01-01'}},
        {'id':'cc-t05-fee-sample','title':'CC Fee sample import','url':'https://example.org/fee-sample','category':'Free sample — official offer review required','status':'listed','source':'TrySpree by-mail sample listing','sampleCostEvidence':'fee-required','evidence':{'schemaVersion':1,'sourceKind':'third-party-listing','costState':'known-fee','deadlineState':'not-reported'}},
    ]
    fixture['count'] = len(fixture['items'])
    kinds = {}
    for item in fixture['items']:
        kind = 'directory' if item.get('status') == 'directory' else item.get('evidence',{}).get('sourceKind','unclassified-listing')
        kinds[kind] = kinds.get(kind,0)+1
    fixture['evidenceSummary'] = {'schemaVersion':1,'sourceRecords':fixture['count'],'sourceKinds':kinds}
    def assert_card_order(card, title):
        assert card.count()==1, title
        children=card.evaluate("el=>Array.from(el.children).slice(0,3).map(x=>({tag:x.tagName,evidence:x.classList.contains('evidence-card'),source:x.classList.contains('evidence-source')}))")
        assert len(children)==3 and children[0]['tag']=='H3' and children[1]['evidence'] and children[2]['source'], (title, children)
        assert 'Source:' in card.locator('.evidence-source').inner_text(), title
        assert card.locator('.evidence-source').inner_text().replace('Source:','').strip(), title
        assert card.evaluate("el=>{const kids=Array.from(el.children);const actions=el.querySelector('.actions');return !actions||kids.indexOf(actions)>kids.indexOf(el.querySelector('.evidence-source'))}"), title
    for mode,width in [('standard',390),('clear',320)]:
        context=browser.new_context(viewport={'width':width,'height':900},service_workers='block')
        context.route('**/data/discoveries.json*',lambda route:route.fulfill(status=200,content_type='application/json',body=json.dumps(fixture)))
        page=context.new_page()
        errors=[]
        page.on('pageerror',lambda error:errors.append(str(error)))
        page.goto('http://127.0.0.1:8765/',wait_until='networkidle')
        if mode=='standard':
            page.locator('#cvChooseStandard').click()
        else:
            page.locator('#cvChooseClear').click()
            page.locator('#cvSize').select_option('40')
            page.locator('#cvColor').select_option('yellow')
            page.locator('#cvSave').click()
            page.locator('#cvSkip').click()
        page.evaluate("tab('discoveries')")
        for title,label,blocked in [('CC Fee alert','Required fee recorded — blocked',True),('CC Future date','Source-reported deadline:',False),('CC Expired date','Expired — do not pursue',True),('CC Unsupported','Total cost not confirmed',False),('CC Missing date','No confirmed deadline',False),('CC Conflicting dates','Conflicting dates',False),('CC Free delivery sample','Source reports free delivery; item cost unconfirmed',False),('Unclaimed Property Search','Reference directory',True)]:
            page.locator('#discoverySearch').fill(title)
            card=page.locator('#discoveryList article').filter(has_text=title)
            assert card.count()==1, title
            assert label in card.locator('.evidence-card').inner_text(), title
            assert card.locator('[data-add-discovery]').count()==(0 if blocked else 1),title
            assert card.locator('h3').inner_text()==title
            assert_card_order(card,title)
            assert page.evaluate('document.body.scrollWidth <= innerWidth + 1'),title
        assert f"{fixture['count']} source records" in page.locator('#discoveryMeta').inner_text()
        assert f"{kinds.get('directory',0)} reference director" in page.locator('#discoveryMeta').inner_text()
        page.evaluate("tab('samples')")
        assert '2 held back: 1 expired / 1 required fee' in page.locator('#sampleImportStatus').inner_text()
        assert page.evaluate("!db.sampleRequests.some(x=>['CC Expired sample import','CC Fee sample import'].includes(x.title))")
        # Preserve a previous saved sample instead of deleting or auto-importing it again.
        page.evaluate("""db.sampleRequests.push({id:'cc-t05-history',title:'CC Expired sample import',url:'https://example.org/expired-sample',category:'Free sample',status:'Received',cost:'unknown',notes:'Preserve historical record'});renderSamples()""")
        page.locator('#sampleSearch').fill('CC Expired sample import')
        history = page.locator('#sampleList article').filter(has_text='CC Expired sample import')
        assert 'Saved earlier — check before acting' in history.inner_text()
        assert history.locator('[data-sample-status],[data-auto-sample]').count()==0
        assert page.evaluate("db.sampleRequests.find(x=>x.id==='cc-t05-history').status")=='Received'
        assert page.evaluate('document.body.scrollWidth <= innerWidth + 1'), 'sample history overflow'
        page.locator('#sampleSearch').fill('NeilMed')
        sample=page.locator('#sampleList article').filter(has_text='NeilMed')
        assert 'Source reports a free item; delivery cost unconfirmed' in sample.locator('.evidence-card').inner_text()
        assert_card_order(sample,'NeilMed')
        assert 'Freeflys sample directory' in sample.locator('.evidence-source').inner_text()
        page.locator('#sampleSearch').fill('CC Free delivery sample')
        sample=page.locator('#sampleList article').filter(has_text='CC Free delivery sample')
        assert 'Source reports free delivery; item cost unconfirmed' in sample.locator('.evidence-card').inner_text()
        assert 'No confirmed deadline' in sample.locator('.evidence-card').inner_text()
        assert_card_order(sample,'CC Free delivery sample')
        assert 'TrySpree by-mail sample listing' in sample.locator('.evidence-source').inner_text()
        assert page.evaluate('document.body.scrollWidth <= innerWidth + 1'), 'sample card overflow'
        page.evaluate("db.opportunities=[{id:'evidence-fee',title:'CC Fee alert',status:'pending',category:'Other',url:'https://example.org/fee-alert',cost:0,cash:50,prob:50,time:15}];render();tab('queue')")
        page.locator('#vDecisionFilters [data-v-filter=check]').click()
        approval=page.locator('#queueList .v-decision').filter(has_text='CC Fee alert')
        assert 'Required fee recorded — blocked' in approval.locator('.evidence-card').inner_text()
        assert approval.locator('[data-approve]').count()==0
        assert_card_order(approval,'CC Fee alert')
        assert 'Example public feed' in approval.locator('.evidence-source').inner_text()
        assert page.evaluate('document.body.scrollWidth <= innerWidth + 1'), 'approval card overflow'
        assert not errors, errors
        print('Integrated evidence cards passed',mode,width,'DOM reading order, source provenance, missing/conflicting deadlines, free delivery and fee/expiry action gates')
        context.close()
    import runpy
    from pathlib import Path
    check_companion = runpy.run_path(str(Path(__file__).with_name('companion-browser.py')))['check']
    for mode in ('standard', 'clear'):
        check_companion(browser, mode)
    browser.close()
