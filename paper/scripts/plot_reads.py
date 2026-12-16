"""Figure 5. Completion-time distributions and cold replay rates."""
from matplotlib.lines import Line2D
from matplotlib import pyplot as plt


def draw(requests, replay, output):
    """Four absolute latency distributions and three relative rates per device."""
    from math import floor, ceil, log2, log10
    from matplotlib.ticker import NullLocator
    arms = ['DREAM','MCAP-Zstd3','MCAP-Zstd19','MCAP-LZ4']
    marks = [('s','black'),('o','white'),('^','black'),('D','white')]
    devices = ['HDD','NVMe']
    units = [('W1','W1  Topic window'),('W2','W2  Replay suffix'),('W3','W3  Scan + support'),
             ('W4','W4  History'),('first','First message')]
    fig = plt.figure(figsize=(7.,3.0))
    fig.text(.005,.945,'(a) Completion time and paired speedup',fontsize=8.5)
    fig.text(.586,.945,'(b) Full-topic replay',fontsize=8.5)
    def key(i):
        marker,fill = marks[i]
        return Line2D([],[],color='black',marker=marker,ms=4,mfc=fill,mec='black',
                      mew=.7,lw=.6,label=arms[i])
    for start,mid in [(0,.268),(1,.787)]:
        fig.legend(handles=[key(i) for i in range(start,4)],loc='center',
            bbox_to_anchor=(mid,.895),frameon=False,ncol=4-start,fontsize=6.8,
            handlelength=1.25,handletextpad=.32,columnspacing=.8,borderaxespad=0)
    def dot(ax,x,y,i):
        marker,fill = marks[i]
        ax.plot(x,y,marker,ms=3.1,mfc=fill,mec='black',mew=.72,zorder=4)
    def panel(left,width,device):
        ax = fig.add_axes([left/7,.135,width/7,.625])
        ax.set_xscale('log')
        ax.set_title(device,fontsize=7.8,pad=4)
        ax.xaxis.set_minor_locator(NullLocator())
        ax.tick_params(axis='y',length=0,labelsize=6.9,pad=3)
        ax.tick_params(axis='x',labelsize=6.4,pad=2,length=2.6)
        ax.grid(axis='x',color='.87',lw=.45)
        ax.spines[['top','right','left']].set_visible(False)
        return ax
    times = [r[k] for d in requests.values() for vals in d.values() for r in vals['readers'].values()
             for k in ('PfiftyMS','PninetyfiveMS','MaxMS')]
    first = floor(log10(min(times)))
    last = ceil(log10(max(times)))
    ticks = [10**e for e in range(first,last+1) if (e-first)%2==0]
    for i,dev in enumerate(devices):
        ax = panel(.94+1.53*i,1.08,dev)
        ax.set_xticks(ticks,[f'{x/1000:g}k' if x>=1000 else f'{x:g}' for x in ticks])
        ax.set_xlim(min(times)*.75,max(times)*1.3)
        ax.set_ylim(-.48,4.48)
        ax.set_yticks(range(4,-1,-1),[txt if i==0 else '' for _,txt in units])
        ax.text(1.34,1.03,'Paired',ha='right',va='bottom',fontsize=6.5,transform=ax.transAxes)
        for row,(pat,_) in enumerate(units):
            stats = requests[dev][pat]
            for j,a in enumerate(arms):
                pos = 4-row+(.33-.22*j)
                vals = stats['readers'][a]
                lo,hi = vals['PfiftyMS'],vals['MaxMS' if pat in ('W2','first') else 'PninetyfiveMS']
                ax.plot([lo,hi],[pos,pos],lw=.64,color='black')
                ax.plot(hi,pos,'|',ms=2.7,mew=.6,color='black')
                dot(ax,lo,pos,j)
                if j:
                    ratio = stats['ratios'][a]['PairedPfiftySpeedup']
                    ax.text(1.34,pos,f'{ratio:.2f}×' if ratio<10 else f'{ratio:.1f}×',
                            transform=ax.get_yaxis_transform(),va='center',ha='right',fontsize=6.3)
    vals = [v for t in replay for d in t['devices'].values() for v in d.values()]
    low,high = floor(log2(min(vals+[.95]))),ceil(log2(max(vals+[1.05])))
    ticks = [2**e for e in range(low,high+1) if e%max(1,ceil((high-low)/4))==0]
    for i,dev in enumerate(devices):
        ax = panel(5.04+i*1.03,.88,dev)
        ax.set_xticks(ticks,[f'{x:g}' for x in ticks])
        ax.set_xlim(2**low*.87,2**high*1.13)
        ax.set_ylim(-.5,len(replay)-.5)
        ax.set_yticks(range(len(replay))[::-1],[t['name'] if i==0 else '' for t in replay])
        ax.axvline(1,color='black',lw=.65,ls=(0,(3,2)))
        for y,item in enumerate(reversed(replay)):
            for j,a in enumerate(arms[1:],1):
                ratio = item['devices'][dev][a]
                pos = y+(.48-.24*j)
                ax.plot([1,ratio],[pos,pos],lw=.5,color='.45')
                dot(ax,ratio,pos,j)
    fig.text(.34,.019,'Median to p95 or maximum (ms, log scale)',ha='center',fontsize=7.6)
    fig.text(.843,.019,'DREAM / MCAP rate (log scale)',ha='center',fontsize=7.6)
    fig.savefig(output)
    plt.close(fig)
