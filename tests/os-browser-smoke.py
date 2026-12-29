"""Browser checks for WINNER's app shell. Run with playwright and chromium installed."""
import json, os
from datetime import datetime, timezone
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, **({'executable_path':os.environ['CHROMIUM_PATH']} if os.environ.get('CHROMIUM_PATH') else {}))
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
        # A personally completed action, followed by its single realized receipt.
        page.locator('#vNewCase').click()
        page.locator('#vCaseTitle').fill('Test recovery')
        page.locator('#vCaseExpected').fill('95')
        page.locator('#vCaseFollow').fill(datetime.now().date().isoformat())
        page.locator('#vCaseConfirmed').check()
        page.locator('#vCaseForm button[type=submit]').click()
        assert 'Test recovery' in page.locator('#vRecoveryList').inner_text()
        assert 'Follow-up due' in page.locator('#vRecoveryList').inner_text()
        page.locator('[data-v-case-receive]').click()
        page.locator('#winCash').fill('75')
        page.locator('#winForm button.primary').click()
        page.locator('[data-v-recovery=resolved]').click()
        assert 'Received · ledger' in page.locator('#vRecoveryList').inner_text()
        assert '$75.00' in page.locator('#vLearning').inner_text()
        page.reload(wait_until='networkidle')
        page.locator('[data-v-recovery=resolved]').click()
        assert 'Received · ledger' in page.locator('#vRecoveryList').inner_text()
        assert page.evaluate("JSON.parse(localStorage.getItem('fve-v1')).wins.length") == 1
        assert page.evaluate("JSON.parse(localStorage.getItem('fve-v1')).wins[0].recoveryId")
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
        assert '1 of 2' in page.locator('#pWeekCoverage').inner_text()
        assert page.evaluate('document.body.scrollWidth <= innerWidth + 1'), 'Autopilot horizontal overflow'
        assert not errors, errors
        print(name, 'passed navigation, mission, recovery, approval, autopilot timer and outcome accounting')
        context.close()
    browser.close()
