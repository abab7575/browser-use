"""Overlay every SMR monument on the eastern Newgrange floodplain to check whether rings seen at peak stress are already recorded."""
import sys; sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
import numpy as np, pandas as pd, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, importlib
from common import CACHE, DATA, OUT
A=importlib.import_module('06_analysis')
smr=pd.read_csv(DATA/'smr_all_in_box.csv')
r,c=A.rc(-6.4685,53.6900); r,c,h=int(r),int(c),60
fig,ax=plt.subplots(1,3,figsize=(21,7.5))
for j,d in enumerate(['2017-07-17','2018-06-30','2018-07-10']):
    D=np.load(CACHE/f'{d}.npz'); im=np.clip(np.dstack([D['B04'],D['B03'],D['B02']])/0.16,0,1)[r-h:r+h,c-h:c+h]
    ax[j].imshow(im,interpolation='nearest'); ax[j].set_title(d + ' true colour; red + = every recorded SMR monument', fontsize=9)
    for _,s in smr.iterrows():
        rr,cc=A.rc(s.LONGITUDE,s.LATITUDE)
        if abs(rr-r)<h and abs(cc-c)<h:
            ax[j].plot(cc-c+h,rr-r+h,'r+',ms=7); ax[j].annotate(s.SMRS[2:9]+' '+str(s.MONUMENT_CLASS)[:16],(cc-c+h,rr-r+h),fontsize=5.5,color='yellow',xytext=(2,2),textcoords='offset points')
    ax[j].set_xlim(-.5,2*h-.5); ax[j].set_ylim(2*h-.5,-.5)
plt.tight_layout(); plt.savefig(OUT / 'map_newgrange_east_with_SMR.png', dpi=130)
