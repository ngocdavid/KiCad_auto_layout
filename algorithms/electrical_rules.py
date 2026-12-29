"""Fail-closed ARM board routing-policy audit (not an SI/EMI simulator)."""
from __future__ import annotations

CRITICAL = {'crystal','clock','usb','ethernet','ddr','qspi_high_speed','rf',
            'switching_power','analog_sensitive','differential','controlled_impedance',
            'high_current','isolation'}
ORDINARY = {'gpio','uart_low_speed','i2c_low_speed','spi_low_speed','control','other_low_speed'}
ALL = CRITICAL | ORDINARY

def review(doc, net_names):
    """Returns hard errors and protected nets, refusing unsupported assurances.

    Required when the router is used for ARM boards; no impedance/EMC numerical
    limits are assumed. Any numerical rule must be backed by a source document.
    """
    errors=[]; warnings=[]; protected=set();names=set(net_names)
    if not isinstance(doc,dict):return {'errors':['electrical profile must be an object'], 'warnings':[], 'protected_nets':[]}
    if doc.get('status')!='ENGINEER_REVIEWED':errors.append('electrical.status must be ENGINEER_REVIEWED')
    mcu=doc.get('device',{})
    if not all(isinstance(mcu.get(x),str) and mcu.get(x).strip() for x in ('mpn','datasheet')):
        errors.append('Exact device MPN and datasheet reference required')
    stack=doc.get('stackup',{})
    layers=stack.get('layers',[])
    if not layers or len(set(layers))!=len(layers):errors.append('Explicit, unique copper stackup layers required')
    if not stack.get('fabricator_confirmed'):errors.append('Stackup must be fabricator-confirmed')
    if not stack.get('reference_planes_reviewed'):errors.append('Reference plane continuity must be reviewed')
    if not stack.get('dielectric_document'):errors.append('Dielectric/thickness evidence required (no inferred impedance)')
    classified=doc.get('nets',{})
    if not isinstance(classified,dict):return {'errors':errors+['electrical.nets must be an object'], 'warnings':warnings, 'protected_nets':[]}
    missing=names-set(classified)
    if missing:errors.append('Unclassified nets: '+', '.join(sorted(missing)))
    for name,rule in classified.items():
        if name not in names:
            warnings.append(f'{name}: rule refers to net not in candidate input')
            continue
        if not isinstance(rule,dict):errors.append(f'{name}: invalid rule');continue
        kind=rule.get('kind')
        if kind not in ALL:errors.append(f'{name}: missing/invalid kind');continue
        if kind in CRITICAL:
            protected.add(name)
            if not rule.get('specialist_review'):
                errors.append(f'{name}: {kind} requires specialist review')
        else:
            if rule.get('return_path')!='VERIFIED_CONTINUOUS':
                errors.append(f'{name}: no verified continuous reference/return path')
            if not rule.get('width_clearance_source'):
                errors.append(f'{name}: track width/clearance lacks netclass or engineer evidence')
            if kind in ('spi_low_speed','uart_low_speed') and rule.get('speed_reviewed') is not True:
                errors.append(f'{name}: speed/edge-rate not reviewed')
    # Documentation cross-checks: review is mandatory, not merely best practice.
    checks=doc.get('checks',{})
    for key in ('power_integrity','decoupling_loops','clock_separation','emi_return_paths','connector_esd'):
        if checks.get(key)!='REVIEWED':errors.append(f'check not reviewed: {key}')
    if doc.get('requires_controlled_impedance') and not doc.get('field_solver_report'):
        errors.append('Controlled impedance requires verified stackup and field-solver report')
    return {'errors':errors,'warnings':warnings,'protected_nets':sorted(protected),
        'status':'PASS' if not errors else 'BLOCKED',
        'limitations':['Policy audit only: no automatic return-plane polygon, impedance, SI, PI or EMC proof']}
