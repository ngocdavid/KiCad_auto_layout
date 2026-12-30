#!/usr/bin/env python3
"""Review KiCad BOM for purchasing completeness, DNP/variant tracking, and duplicate references."""
import argparse, csv, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts')]

DNP_TRUE = {'1', 'y', 'yes', 'true', 'dnp', 'x', 'do not populate', 'excluded'}
POPULATE_FALSE = {'0', 'n', 'no', 'false', 'dnp'}


def _is_dnp(row, keys):
    if keys.get('dnp'):
        val = (row.get(keys['dnp']) or '').strip().lower()
        if val in DNP_TRUE:
            return True
    if keys.get('populate'):
        val = (row.get(keys['populate']) or '').strip().lower()
        if val in POPULATE_FALSE:
            return True
    return False


def _split_refs(ref_text):
    return [tok.strip() for tok in re.split(r'[\s,;]+', ref_text or '') if tok.strip()]


def audit(path, mpn_field='MPN', variant=None, ignore_dnp_mpn=True):
    with Path(path).open(newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        headers = reader.fieldnames or []
        rows = list(reader)
    norm = {h.lower().strip(): h for h in headers}
    aliases = {
        'reference': ['reference', 'references', 'ref', 'refs', 'designator'],
        'value': ['value'],
        'footprint': ['footprint'],
        'mpn': [mpn_field.lower(), 'manufacturer part number', 'mfr part number', 'mfg part number', 'manufacturer_part_number'],
        'manufacturer': ['manufacturer', 'mfr', 'mfg'],
        'dnp': ['dnp', 'do not populate', 'do_not_populate', 'exclude from bom', 'exclude_from_bom'],
        'populate': ['populate', 'fitted'],
        'supplier_pn': ['lcsc', 'lcsc part', 'lcsc part #', 'supplier pn', 'supplier part number', 'digikey', 'mouser'],
    }
    keys = {k: next((norm[a] for a in vals if a in norm), None) for k, vals in aliases.items()}
    findings = []
    dnp_refs = []
    dnp_rows = 0
    seen_refs = {}
    for i, row in enumerate(rows, 2):
        ref = (row.get(keys['reference']) or '').strip() if keys['reference'] else 'row ' + str(i)
        is_dnp = _is_dnp(row, keys)
        if is_dnp:
            dnp_rows += 1
            if keys['reference'] and ref:
                dnp_refs.extend(_split_refs(ref))
        required = ('reference', 'value', 'footprint') if (is_dnp and ignore_dnp_mpn) else ('reference', 'value', 'footprint', 'mpn')
        for field in required:
            if not keys[field] or not (row.get(keys[field]) or '').strip():
                findings.append({'row': i, 'ref': ref, 'type': 'missing_' + field})
        if keys['reference'] and ref:
            for single in _split_refs(ref):
                if single in seen_refs:
                    findings.append({'row': i, 'ref': single, 'type': 'duplicate_reference', 'first_row': seen_refs[single]})
                else:
                    seen_refs[single] = i
    return {
        'rows': len(rows),
        'populated_rows': len(rows) - dnp_rows,
        'dnp_rows': dnp_rows,
        'dnp_refs': sorted(set(dnp_refs)),
        'variant': variant,
        'columns': headers,
        'fields': keys,
        'findings': findings,
        'pass': len(findings) == 0,
        'note': 'Does not validate supplier stock, footprint dimensions, polarity, pinout or lifecycle; review manufacturer datasheets manually.',
    }


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('bom')
    p.add_argument('-o', '--output', required=True)
    p.add_argument('--mpn-field', default='MPN')
    p.add_argument('--variant', help='Optional KiCad Design Variant label recorded in audit output')
    p.add_argument('--require-dnp-mpn', action='store_true', help='Require MPN even for rows explicitly marked DNP')
    a = p.parse_args()
    result = audit(a.bom, mpn_field=a.mpn_field, variant=a.variant, ignore_dnp_mpn=not a.require_dnp_mpn)
    out = Path(a.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print('BOM audit', 'PASS' if result['pass'] else 'REVIEW REQUIRED', len(result['findings']), 'findings')
