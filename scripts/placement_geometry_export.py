#!/usr/bin/env python3
"""Export native courtyard geometry with explicit exceptions and bounded SWIG worker."""
import argparse,hashlib,json,math,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts')]

SPECIAL={'graphic','fiducial','mounting_hole','test_point','solder_jumper','mechanical','other'}

def courtyard(fp,layer):
    """Build cache only when empty; never treat an empty polygon as valid."""
    c=fp.GetCachedCourtyard(layer)
    if c.OutlineCount()==0:
        build=getattr(fp,'BuildCourtyardCaches',None)
        if callable(build):build();c=fp.GetCachedCourtyard(layer)
    if c.OutlineCount()<=0:return None
    bb=c.BBox()
    return bb if bb.GetWidth()>0 and bb.GetHeight()>0 else None

def special_hint(fp,p):
    """Hints are not exemptions. Never infer absence of mechanical occupancy."""
    ref=fp.GetReference().upper();pads=list(fp.Pads())
    flags=int(fp.GetAttributes()) if hasattr(fp,'GetAttributes') else 0
    hints=[n for n in ('FP_EXCLUDE_FROM_BOM','FP_EXCLUDE_FROM_POS_FILES','FP_BOARD_ONLY') if flags & getattr(p,n,0)]
    if ref.startswith('LOGO') and not pads:kind='graphic'
    elif ref.startswith('FID'):kind='fiducial'
    elif ref.startswith('TP'):kind='test_point'
    elif ref.startswith('JP'):kind='solder_jumper'
    elif ref.startswith('H') and pads and all(not pad.GetNetname() for pad in pads):kind='mounting_hole'
    else:kind='unclassified'
    return {'suggested_category':kind,'attribute_hints':hints,'pad_count':len(pads)}

def exception_box(entry,observed):
    if not isinstance(entry,dict) or entry.get('category') not in SPECIAL or not isinstance(entry.get('rationale'),str) or not entry['rationale'].strip() or not isinstance(entry.get('source'),str) or not entry['source'].strip():
        raise ValueError('Special footprint needs category, rationale and engineering source')
    vals=entry.get('local_envelope_mm')
    if not isinstance(vals,list) or len(vals)!=4 or any(isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x) for x in vals):raise ValueError('Invalid reviewed envelope')
    x1,y1,x2,y2=vals
    if x1>=x2 or y1>=y2 or x1>observed[0] or y1>observed[1] or x2<observed[2] or y2<observed[3]:raise ValueError('Reviewed envelope must contain observed footprint bounding box')
    return vals

def _export_native(board_path,out,strict=True,exceptions=None):
    try:import pcbnew as p
    except ImportError as e:raise RuntimeError('Install KiCad Python pcbnew and configure interpreter') from e
    b=p.LoadBoard(str(board_path))
    if b is None:raise ValueError('Cannot load board')
    box=b.GetBoardEdgesBoundingBox()
    if box.GetWidth()<=0 or box.GetHeight()<=0:raise ValueError('No valid Edge.Cuts bounding box')
    bounds=[p.ToMM(box.GetLeft()),p.ToMM(box.GetTop()),p.ToMM(box.GetRight()),p.ToMM(box.GetBottom())]
    fs=[];nets={};warnings=[];unverified=[];used=set();special={}
    if exceptions:
        doc=json.loads(Path(exceptions).read_text(encoding='utf-8'))
        if doc.get('schema')!='kicad-courtyard-exceptions-v361' or doc.get('board_sha256')!=hashlib.sha256(Path(board_path).read_bytes()).hexdigest() or not isinstance(doc.get('footprints'),dict):raise ValueError('Invalid/stale courtyard exceptions file')
        special=doc['footprints']
    for fp in b.GetFootprints():
        ref=fp.GetReference();pos=fp.GetPosition();x,y=p.ToMM(pos.x),p.ToMM(pos.y);side='B' if fp.IsFlipped() else 'F'
        layer=p.B_CrtYd if side=='B' else p.F_CrtYd
        def coords(bb):return [p.ToMM(bb.GetLeft())-x,p.ToMM(bb.GetTop())-y,p.ToMM(bb.GetRight())-x,p.ToMM(bb.GetBottom())-y]
        cb=None;status='NATIVE_COURTYARD';hint={};exception=None
        try:
            bb=courtyard(fp,layer)
            if bb is not None:cb=coords(bb)
        except (AttributeError,TypeError,RuntimeError) as exc:warnings.append(f'{ref}: courtyard extraction failed: {exc}')
        if cb is None:
            hint=special_hint(fp,p)
            observed=coords(fp.GetBoundingBox(False,False))
            if ref in special:
                exception=special[ref];cb=exception_box(exception,observed);used.add(ref)
                status='DECLARED_SPECIAL_ENVELOPE_REVIEW_REQUIRED'
                warnings.append(f'{ref}: explicit special envelope; locked on both sides, human mechanical review required')
            elif strict:raise ValueError(f'{ref}: missing/invalid {side}.CrtYd; hints={hint}; repair or provide board-bound reviewed envelope')
            else:
                cb=observed;status='UNVERIFIED_FALLBACK';unverified.append(ref)
                warnings.append(f'{ref}: unverified bounding box; review only, optimizer blocked')
        pads=[]
        for pad in fp.Pads():
            pp=pad.GetPosition();n=str(pad.GetNumber());name=pad.GetNetname()
            pads.append({'number':n,'dx':round(p.ToMM(pp.x)-x,6),'dy':round(p.ToMM(pp.y)-y,6),'net':name})
            if name:nets.setdefault(name,set()).add((ref,n))
        f={'ref':ref,'x':round(x,6),'y':round(y,6),'rotation':float(fp.GetOrientationDegrees()),'reference_rotation':float(fp.GetOrientationDegrees()),'side':side,'locked':bool(fp.IsLocked()) or exception is not None,'local_courtyard':[round(t,6) for t in cb], 'pads':pads,'geometry_status':status,'classification_hint':hint,'width':cb[2]-cb[0],'height':cb[3]-cb[1]}
        if exception is not None:f.update({'occupies_both_sides':True,'special_envelope':exception})
        fs.append(f)
    if set(special)!=used:raise ValueError('Unused or unknown courtyard exception(s): '+str(sorted(set(special)-used)))
    data={'schema':'kicad-auto-layout-v2.6-board-1','source_board':str(Path(board_path).resolve()),'source_sha256':hashlib.sha256(Path(board_path).read_bytes()).hexdigest(),'board':bounds,'footprints':fs,'nets':[{'name':name,'refs':sorted({r for r,n in nets_}),'pins':[list(x) for x in sorted(nets_)]} for name,nets_ in sorted(nets.items())], 'geometry_status':'REVIEW_ONLY' if unverified else 'CANDIDATE_GEOMETRY_REVIEW_REQUIRED','unverified_refs':unverified,'warnings':warnings+['Courtyard AABBs are conservative. Native KiCad DRC remains mandatory.','Board bounds are rectangular envelope, not exact Edge.Cuts topology.']}
    Path(out).write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8');return data

def export(board_path,out,strict=True,exceptions=None):
    from native_worker import output_call
    if Path(board_path).resolve()==Path(out).resolve() or (exceptions and Path(exceptions).resolve()==Path(out).resolve()):raise ValueError('Refusing to overwrite input')
    return output_call('placement_geometry_export','_export_native',(board_path,),out,{'strict':strict,'exceptions':exceptions})

def main():
    a=argparse.ArgumentParser();a.add_argument('board');a.add_argument('-o','--output',required=True);a.add_argument('--allow-fallback',action='store_true',help='Review only; never use for placement optimization');a.add_argument('--exceptions',help='Board-hash-bound explicit special footprint envelope JSON');z=a.parse_args()
    try:
        d=export(z.board,z.output,not z.allow_fallback,z.exceptions);print('exported',len(d['footprints']),'footprints;',d['geometry_status'])
    except (ValueError,RuntimeError,OSError) as e:print('ERROR:',e,file=sys.stderr);sys.exit(2)
if __name__=='__main__':main()
