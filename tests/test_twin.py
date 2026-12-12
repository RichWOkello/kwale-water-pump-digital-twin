import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pandas as pd
import numpy as np
from twin import features,physics,evaluate

def test_causality_and_missing():
    # Artificial unit-test fixture only; never used as project data.
    d=pd.DataFrame({'pumpid':['T']*104,'period':range(1,105),'volume':np.arange(104,dtype=float)})
    d.loc[4,'volume']=np.nan
    f=features(d)
    assert np.isnan(f.loc[5,'lag1'])
    assert f.loc[10,'lag1']==9
    d.loc[10,'volume']=999
    assert features(d).loc[10,'past_median']==f.loc[10,'past_median']
    t,m=evaluate(f)
    assert t.period.min()>52 and 'baseline' in m

def test_physics():
    a=physics(50,150,30,.8,15); b=physics(50,150,30,.4,15)
    assert np.isclose(a['litres_per_min'],2*b['litres_per_min'])
    assert a['hydraulic_power_W']>0

from twin import load_data,PREVIEW,hydraulic,spectral_features,review_table

def test_genuine_preview():
    d,l=load_data(PREVIEW); f=features(d); assert len(l)==4 and len(f)==416
    assert f.volume.notna().sum()==333
    assert f.loc[(f.pumpid=='A/01/09') & (f.period==1),'volume'].iloc[0]==34878.666666666664
    t,m=evaluate(f); assert len(t)==117 and t.period.min()>52
    assert np.isfinite(m['baseline']['MAE'])
    assert review_table(f,1).shape[0]==4

def test_hydraulic_consistency():
    a=hydraulic(); b=hydraulic(efficiency=.4); assert np.isclose(a['flow_lpm'],2*b['flow_lpm']); assert np.isclose(a['pressure_kpa'],147.15); assert a['estimated_input_w']>=a['delivered_power_w']; assert hydraulic(mechanical=.45)['handle_force_n']>a['handle_force_n']

def test_fft_known_frequency():
    # Artificial signal for numerical unit testing only.
    fs=128; t=np.arange(256)/fs; m,f,a=spectral_features(np.sin(2*np.pi*12*t),fs); assert m['dominant_hz']==12; assert np.isclose(m['rms'],2**-.5)
    import pytest
    with pytest.raises(ValueError): spectral_features(np.ones(64),0)
    with pytest.raises(ValueError): spectral_features([np.nan]*64,128)

def test_forecast_future_not_in_training_features():
    d,_=load_data(PREVIEW); a=features(d); d.loc[d.period>52,'volume']*=10; b=features(d); pd.testing.assert_frame_equal(a[a.period<=52],b[b.period<=52])
