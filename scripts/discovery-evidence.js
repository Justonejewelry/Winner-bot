/* CC-002: read-only public evidence normalizer. Never an approval/fee guard. */
(function(root, factory) {
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.ChicaEvidence = api;
})(typeof globalThis === 'object' ? globalThis : this, function() {
  'use strict';
  const object = v => v !== null && typeof v === 'object' && !Array.isArray(v);
  const kinds = ['official-listing', 'previously-located', 'third-party-listing', 'unclassified-listing'];
  const costs = ['unknown', 'unrecognized', 'known-fee', 'source-reports-free-item', 'source-reports-free-delivery'];
  const deadlines = ['not-reported', 'invalid', 'conflicting', 'expired', 'date-reported'];
  const date = value => {
    if (typeof value !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(value) || value.slice(0,4)==='0000') return '';
    const ms = Date.parse(value + 'T00:00:00Z');
    return Number.isFinite(ms) && new Date(ms).toISOString().slice(0,10) === value ? value : '';
  };
  const localToday = () => {
    const now = new Date();
    return [now.getFullYear(), String(now.getMonth()+1).padStart(2,'0'), String(now.getDate()).padStart(2,'0')].join('-');
  };
  const dayDiff = (a,b) => (Date.parse(a+'T00:00:00Z')-Date.parse(b+'T00:00:00Z'))/86400000;
  const httpsHost = value => {
    if (typeof value !== 'string') return '';
    try {
      const url = new URL(value);
      return url.protocol === 'https:' && !url.username && !url.password ? url.hostname : '';
    } catch { return ''; }
  };
  const rawDate = (value,today) => {
    if (value === undefined || value === null || value === '') return {day:'', bad:false};
    if (typeof value !== 'string') return {day:'',bad:true};
    let day = date(value.trim().slice(0,10));
    if (!day) {
      const m = value.trim().match(/^(\d{1,2})\/(\d{1,2})\/(\d{4})$/);
      if (m) day = date(m[3]+'-'+m[1].padStart(2,'0')+'-'+m[2].padStart(2,'0'));
    }
    return {day, bad: !day || +day.slice(0,4) > +today.slice(0,4)+5};
  };

  function readPublicEvidence(input, today = localToday()) {
    if (!date(today)) throw new TypeError('Expected a local calendar date (YYYY-MM-DD)');
    const row = object(input) ? input : {};
    const e = object(row.evidence) ? row.evidence : {};
    const schemaState = row.evidence == null ? 'legacy' : e.schemaVersion === 1 ? 'v1' : 'unsupported';
    const v1 = schemaState === 'v1';
    const directory = row.status === 'directory' || (v1 && e.sourceKind === 'directory');
    const out = {schemaState,sourceKind:directory?'directory':'unclassified-listing',
      costState:directory?'not-applicable':'unknown',deadlineState:directory?'not-applicable':'not-reported',
      deadline:'',costCheckedOn:'',eligibilityState:directory?'not-applicable':'unverified',
      userVerificationState:directory?'not-applicable':'not-verified'};
    if (directory) return out;
    if (v1 && kinds.includes(e.sourceKind)) {
      const source=typeof row.source==='string'?row.source:'', host=httpsHost(row.url);
      if (e.sourceKind==='official-listing' &&
          ((source==='Grants.gov public API' && ['grants.gov','www.grants.gov'].includes(host)) ||
           (source==='FTC active refund notices' && ['ftc.gov','www.ftc.gov'].includes(host)))) out.sourceKind=e.sourceKind;
      if (e.sourceKind==='previously-located' && source==='Sponsor campaign library (previously located)') out.sourceKind=e.sourceKind;
      if (e.sourceKind==='third-party-listing' &&
          (source.includes('(third-party index)') || ['Freeflys sample directory','TrySpree by-mail sample listing'].includes(source))) out.sourceKind=e.sourceKind;
    }
    // A source claim never establishes total cost. A fee warning always wins over free wording.
    if (row.sampleCostEvidence === 'fee-required' || e.costState === 'known-fee') {
      out.costState='known-fee';
    } else if (v1 && costs.includes(e.costState)) {
      if (e.costState === 'unrecognized') out.costState='unrecognized';
      const expected = e.costState === 'source-reports-free-item' ? 'free-item'
        : e.costState === 'source-reports-free-delivery' ? 'free-delivery' : '';
      const checked = date(e.costCheckedOn);
      if (expected && checked && checked===row.sampleCheckedOn &&
          dayDiff(today,checked)>=0 && dayDiff(today,checked)<=14 &&
          row.sampleCostEvidence===expected && row.sampleEvidenceType==='official' &&
          httpsHost(row.sampleEvidenceUrl) && ['direct','manual','program'].includes(row.sampleRoute)) {
        out.costState=e.costState;
        out.costCheckedOn=checked;
      }
    } else if (v1 && e.costState != null && e.costState !== 'not-applicable') {
      out.costState='unrecognized';
    }

    // Preserve explicit date warnings. Even a valid date is only a source-reported date.
    const close=rawDate(row.closeDate,today), offer=rawDate(row.sampleOfferDeadline,today);
    const normalized=rawDate(e.deadline,today);
    if (['invalid','anomalous'].includes(row.dateState) || close.bad || offer.bad ||
        (v1 && (normalized.bad || e.deadlineState==='invalid'))) {
      out.deadlineState='invalid';
    } else if ((close.day && offer.day && close.day!==offer.day) ||
               (v1 && (e.deadlineState==='conflicting' ||
                 (normalized.day && [close.day,offer.day].some(d=>d && d!==normalized.day))))) {
      out.deadlineState='conflicting';
    } else if (v1 && deadlines.includes(e.deadlineState) &&
               ['expired','date-reported'].includes(e.deadlineState) &&
               normalized.day && date(e.deadline)===normalized.day) {
      out.deadline=normalized.day;
      out.deadlineState=e.deadlineState==='expired'||normalized.day<today?'expired':'date-reported';
    } else if (v1 && ['expired','date-reported'].includes(e.deadlineState)) {
      out.deadlineState='invalid';
    } else if ((close.day || offer.day) && (close.day || offer.day)<today) {
      // Older feeds can still carry an explicit past deadline; never turn one into an active claim.
      out.deadline=close.day || offer.day;
      out.deadlineState='expired';
    } else if (v1 && e.deadlineState!=null && !deadlines.includes(e.deadlineState)) {
      out.deadlineState='invalid';
    }
    return out;
  }
  return Object.freeze({readPublicEvidence});
});
