# Run from the project root folder.
import sys, os, json, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.axes import Axes
OUT="06_Charts/"
_orig_save=Figure.savefig
Figure.savefig=lambda self,p,*a,**k: _orig_save(self,OUT+os.path.basename(p),*a,**k)
plt.savefig=lambda p,*a,**k: plt.gcf().savefig(p,*a,**k)
Figure.suptitle=lambda self,*a,**k: None
Figure.text=lambda self,*a,**k: None
_ot=Axes.set_title
def st(self,*a,**k):
    if len(self.figure.axes)>1 and "fontsize" in k and k["fontsize"]==10: return _ot(self,*a,**k)
    return None
Axes.set_title=st
_tl=Figure.tight_layout
Figure.tight_layout=lambda self,*a,**k: _tl(self,pad=0.4)
json.dump=lambda *a,**k: None
_up=plt.rcParams.update
def up(d,*a,**k):
    _up(d,*a,**k); _up({"font.family":"Liberation Sans"})
plt.rcParams.update=up
plt.rcParams["font.family"]="Liberation Sans"
p=sys.argv[1]
exec(compile(open(p).read(),p,"exec"),{"__name__":"__main__"})
