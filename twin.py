"""Measured weekly volume analysis and separate idealized pump physics."""
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error
ROOT=Path(__file__).resolve().parent

def load_data(raw=ROOT/'data'/'raw'):
    raw=Path(raw)
    locations=pd.read_csv(raw/'location.csv',dtype={'pumpid':str})
    frames=[]
    for year in (2014,2015):
        wide=pd.read_csv(raw/f'weeklyvol{year}.csv',dtype={'pumpid':str})
        if wide.pumpid.isna().any() or wide.pumpid.duplicated().any():
            raise ValueError(f'Invalid or duplicate pump identifiers in {year}; inspect source before proceeding.')
        long=wide.melt(id_vars='pumpid',value_vars=[str(i) for i in range(1,53)],var_name='week',value_name='volume')
        long['week']=long.week.astype(int)
        long['year']=year
        long['period']=(year-2014)*52+long.week
        long['volume']=pd.to_numeric(long.volume,errors='coerce').where(lambda s:np.isfinite(s) & s.ge(0))
        frames.append(long)
    data=pd.concat(frames,ignore_index=True).sort_values(['pumpid','period'])
    return data,locations

def features(data):
    # Reindex each pump to the complete source week sequence; never bridge gaps with fake data.
    grid=pd.MultiIndex.from_product([data.pumpid.unique(),range(1,105)],names=['pumpid','period'])
    f=data.set_index(['pumpid','period'])[['volume']].reindex(grid).reset_index()
    g=f.groupby('pumpid').volume
    f['history_mean']=g.transform(lambda s:s.shift().expanding(min_periods=1).mean())
    for lag in (1,2,3,4): f[f'lag{lag}']=g.shift(lag)
    f['past_median']=g.transform(lambda s:s.shift(1).rolling(8,min_periods=4).median())
    f['past_mad']=g.transform(lambda s:s.shift(1).rolling(8,min_periods=4).apply(lambda x:np.nanmedian(np.abs(x-np.nanmedian(x))),raw=True))
    scale=1.4826*f.past_mad
    f['score']=(f.volume-f.past_median).abs()/scale.where(scale>0)
    f['review']=f.score.gt(3.5)&f.volume.notna()
    f['sin_week']=np.sin(2*np.pi*((f.period-1)%52)/52)
    f['cos_week']=np.cos(2*np.pi*((f.period-1)%52)/52)
    return f
COLS=['lag1','lag2','lag3','lag4','sin_week','cos_week']
def evaluate(f):
    valid=f.dropna(subset=['volume',*COLS])
    train=valid[valid.period<=52]; test=valid[valid.period>52].copy()
    if min(len(train),len(test))<10: raise ValueError('Insufficient complete observations for chronological evaluation.')
    model=RandomForestRegressor(n_estimators=100,min_samples_leaf=5,random_state=42,n_jobs=-1)
    model.fit(train[COLS],train.volume)
    test['prediction']=model.predict(test[COLS]); test['baseline']=test.lag1
    metrics={name:{'MAE':float(mean_absolute_error(test.volume,test[name])),'RMSE':float(np.sqrt(mean_squared_error(test.volume,test[name])))} for name in ['prediction','baseline']}
    return test,metrics

def physics(diameter_mm,stroke_mm,cycles_per_min,efficiency,head_m):
    area=np.pi*(diameter_mm/1000)**2/4
    displacement=area*stroke_mm/1000
    flow=displacement*cycles_per_min*efficiency/60
    return {'litres_per_min':flow*60000,'hydraulic_power_W':1000*9.81*head_m*flow,'ideal_piston_force_N':1000*9.81*head_m*area}

PREVIEW=ROOT/'data'/'preview'
RAW=ROOT/'data'/'raw'
def data_mode():
    names=['location.csv','weeklyvol2014.csv','weeklyvol2015.csv']
    if all((RAW/n).is_file() for n in names): return RAW, 'FULL — 2014–2015 official weekly-volume cohort'
    if any((RAW/n).is_file() for n in names): return PREVIEW, 'PREVIEW — incomplete full CSV set; four genuine source records'
    return PREVIEW, 'PREVIEW — four genuine source pump records; not county-wide results'

def hydraulic(head=15, stroke=0.18, speed=30, efficiency=.8, mechanical=.75, lever=3., bore=.05):
    if not (0 < bore and 0 < stroke <= .225 and 0 < speed and 0 <= efficiency <= 1 and 0 < mechanical <= 1 and 0 < lever and 0 <= head):
        raise ValueError('Parameters outside the conceptual model bounds')
    area=np.pi*bore**2/4
    flow=area*stroke*speed/60*efficiency
    pressure=1000*9.81*head
    force=pressure*area
    power=pressure*flow
    # Input work lifts a full swept volume even when some water leaks back.
    return dict(flow_lpm=flow*60000, pressure_kpa=pressure/1000, piston_force_n=force,
                handle_force_n=force/(lever*mechanical), delivered_power_w=power,
                estimated_input_w=pressure*area*stroke*speed/60/mechanical,
                displacement_l=area*stroke*1000)

def review_table(f,period):
    t=f.loc[f.period.eq(period),['pumpid','volume','past_median','score','review']].copy()
    t['state']=np.select([t.volume.isna(),t.review,t.score.isna()],['No reading','Review deviation','Insufficient variability/history'],default='No large deviation')
    return t

def spectral_features(values, fs):
    """Uniformly sampled single-axis acceleration, user-confirmed sampling rate."""
    x=np.asarray(values,dtype=float)
    if x.ndim!=1 or len(x)<32 or not np.isfinite(x).all() or not np.isfinite(fs) or fs<=0:
        raise ValueError('At least 32 contiguous finite samples and positive sampling frequency required.')
    centered=x-x.mean(); win=np.hanning(len(x)); spec=np.abs(np.fft.rfft(centered*win))*2/win.sum(); freq=np.fft.rfftfreq(len(x),1/fs)
    peak=float(freq[1+np.argmax(spec[1:])]) if np.any(spec[1:]>1e-12) else None
    rms=float(np.sqrt(np.mean(centered**2)))
    return dict(rms=rms, peak_to_peak=float(np.ptp(x)), crest=float(np.max(abs(centered))/rms) if rms else None, dominant_hz=peak),freq,spec
