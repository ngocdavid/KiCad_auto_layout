"""Compare KiCad JSON DRC reports on a copied board; do not waive new violations."""
import hashlib,json

def violation_keys(doc):
 if not isinstance(doc,dict) or not isinstance(doc.get('violations'),list) or not isinstance(doc.get('unconnected_items'),list):
  raise ValueError('Unsupported KiCad DRC JSON schema (requires violations and unconnected_items arrays)')
 def keys(items):
  out=[]
  for item in items:
   if not isinstance(item,dict) or not item.get('type'):
    raise ValueError('DRC item has no issue type')
   # Using full normalized record prevents accidental ignoring altered severity/location.
   out.append(json.dumps(item,sort_keys=True,ensure_ascii=False,separators=(',',':')))
  return set(out)
 parity=doc.get('schematic_parity',[])
 if not isinstance(parity,list):raise ValueError('Invalid schematic_parity array')
 return keys(doc['violations']) | {'PARITY:'+x for x in keys(parity)}, keys(doc['unconnected_items'])

def compare(baseline,after,protected_unconnected=()):
 before_v,before_u=violation_keys(baseline)
 after_v,after_u=violation_keys(after)
 new_v=after_v-before_v
 new_u=after_u-before_u
 return {'status':'NO_REGRESSION' if not new_v and not new_u else 'REJECTED',
         'new_violations':len(new_v),'new_unconnected':len(new_u),
         'remaining_unconnected':len(after_u),
         'unconnected_exceptions_not_automatically_approved':len(after_u),
         'baseline_sha256':hashlib.sha256(json.dumps(baseline,sort_keys=True).encode()).hexdigest(),
         'requires_final_zero_violations':True}
