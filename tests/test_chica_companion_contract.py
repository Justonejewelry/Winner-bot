from pathlib import Path

INDEX = Path(__file__).parents[1] / "index.html"

def test_companion_phase_a_is_present_and_safe():
    html = INDEX.read_text(encoding="utf-8")
    assert 'id="companionDialog"' in html
    assert 'id="companionOpen"' in html
    assert 'data-companion-step="terms"' in html
    assert 'data-companion-step="cost"' in html
    assert 'data-companion-step="privacy"' in html
    assert "window.open(companionUrl" in html
    assert "companionKey='chica.companion.phaseA.v2'" in html\n    assert "companionStorageKey" in html\n    assert "companionResetTransient" in html\n    assert "addEventListener('cancel'" in html\n    assert "Destination: '+url" in html\n    assert "if it is unknown" in html
    assert "passwords, payment details, or Social Security numbers" in html
    assert "Nothing is submitted for you." in html

def test_companion_does_not_claim_autofill_or_store_values():
    html = INDEX.read_text(encoding="utf-8")
    block = html[html.index('id="companionDialog"'):html.index('</script><script id="clearview-script">')]
    assert "autofill" not in block.lower()
    assert "localStorage.setItem(companionStorageKey()" in block
    assert "companionEmail" in block and "companionName" in block
