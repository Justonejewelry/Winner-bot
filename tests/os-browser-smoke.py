"""Browser checks for WINNER's app shell. Run with playwright and chromium installed."""
import json
from datetime import datetime, timezone
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    for name, dimensions in [('mobile', {'width': 390, 'height': 844}), ('desktop', {'width': 1440, 'height': 900})]:
        context = browser.new_context(viewport=dimensions, service_workers='block')
        stamp = datetime.now(timezone.utc).isoformat()
        report = {'generatedAt':stamp,'items':[
            {'id':'new-lead','title':'New example opportunity','url':'https://example.org/new','category':'Official resource directory','status':'listed','changeStatus':'new','verification':'Official government directory; program requirements vary','source':'Example public feed','qualityScore':80,'eligibility':'unknown','dateState':'none'},
            {'id':'old-lead','title':'Old example opportunity','url':'https://example.org/old','category':'Official resource directory','status':'listed','changeStatus':'unchanged','verification':'Official government directory; program requirements vary','source':'Example public feed','qualityScore':80,'eligibility':'unknown','dateState':'none'}
        ],'errors':[],'sources':[],'intelligence':{'schemaVersion':1,'summary':{'new':1,'updated':0,'reappeared':0,'records':2,'notReturned':0,'sourcesHealthy':1,'sourcesChecked':1,'sourcesWithWarnings':0},'sourceHealth':[{'name':'Example public feed','status':'ok','recordsSeen':2,'consecutiveWarnings':0,'lastHealthyAt':stamp}],'history':[]}}
        context.route('**/data/discoveries.json*', lambda route: route.fulfill(status=200, content_type='application/json', body=json.dumps(report)))
        page = context.new_page()
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto('http://127.0.0.1:8765/', wait_until='networkidle')
        assert not errors, errors
        assert page.locator('#osNet').inner_text() == '$0.00'
        assert page.locator('#osIntelNew').inner_text() == '1'
        assert page.locator('#osIntelSources').inner_text() == '1/1'
        page.locator('#osIntelReview').click()
        assert page.locator('#discoveries').is_visible()
        assert page.locator('#discoveryChange').input_value() == 'fresh'
        assert 'New example opportunity' in page.locator('#discoveryList').inner_text()
        assert 'Old example opportunity' not in page.locator('#discoveryList').inner_text()
        page.goto('http://127.0.0.1:8765/', wait_until='networkidle')
        assert page.evaluate('document.body.scrollWidth <= innerWidth + 1'), 'Horizontal overflow'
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
        assert not errors, errors
        print(name, 'passed navigation, mission, persistence, matrix, settings, shortcut')
        context.close()
    browser.close()
