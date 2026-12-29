"""First-order estimates; not compliance or field solver results."""
import argparse,json,math
C=299792458
def pos(*v):
    if any(not isinstance(x,(int,float)) or isinstance(x,bool) or not math.isfinite(x) or x<=0 for x in v): raise ValueError('Positive finite inputs required')
def i2c(vdd,vol,sink_ma,cap_pf,rise_ns):
    pos(vdd,sink_ma,cap_pf,rise_ns)
    if not 0<=vol<vdd: raise ValueError('Invalid VOL')
    lo=(vdd-vol)*1000/sink_ma; hi=rise_ns*1000/(.8473*cap_pf)
    return dict(min_ohm=lo,max_ohm=hi,feasible=lo<=hi)
def delay(length_mm,epsilon_eff):
    pos(length_mm,epsilon_eff)
    if epsilon_eff<1: raise ValueError('Invalid permittivity')
    return dict(delay_ps=length_mm*1e9*math.sqrt(epsilon_eff)/C)
def skew(skew_ps,epsilon_eff):
    pos(skew_ps,epsilon_eff)
    if epsilon_eff<1: raise ValueError('Invalid permittivity')
    return dict(max_delta_mm=skew_ps*C*1e-9/math.sqrt(epsilon_eff))
def settling(r_ohm,c_pf,bits):
    pos(r_ohm,c_pf,bits)
    if int(bits)!=bits or bits>64: raise ValueError('Invalid ADC bits')
    return dict(min_ns=r_ohm*c_pf*1e-3*(bits+1)*math.log(2))
def rc(r_ohm,c_pf):
    pos(r_ohm,c_pf); return dict(cutoff_hz=1/(2*math.pi*r_ohm*c_pf*1e-12))
def crystal(c1_pf,c2_pf,stray_pf):
    pos(c1_pf,c2_pf)
    if not math.isfinite(stray_pf) or stray_pf<0: raise ValueError('Invalid stray capacitance')
    return dict(load_pf=c1_pf*c2_pf/(c1_pf+c2_pf)+stray_pf)
def pdn(delta_v,delta_i):
    pos(delta_v,delta_i); return dict(target_ohm=delta_v/delta_i)
def voltage_drop(current_a,resistance_ohm):
    pos(current_a,resistance_ohm); return dict(drop_v=current_a*resistance_ohm,loss_w=current_a**2*resistance_ohm)
def margin(period_ns,terms_ns):
    pos(period_ns)
    if any(not math.isfinite(t) or t<0 for t in terms_ns): raise ValueError('Invalid timing terms')
    return dict(margin_ns=period_ns-sum(terms_ns))
CALC={f.__name__:f for f in (i2c,delay,skew,settling,rc,crystal,pdn,voltage_drop,margin)}
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('calculator',choices=CALC); p.add_argument('--params',required=True); a=p.parse_args()
    try: print(json.dumps({'estimate':CALC[a.calculator](**json.loads(a.params)),'status':'PRELIMINARY'},allow_nan=False,indent=2))
    except (ValueError,TypeError,OverflowError) as e: p.error(str(e))
