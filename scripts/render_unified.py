"""Render only the independently visible packet. No keys, outcomes or ID in image pixels."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SOURCE = Path(__file__).resolve().parents[1]/"artifacts/benchmark/unified_v01/requests.jsonl"


def draw(p, directory):
    given=p["task"]=="B"
    context=p["context"]
    g=context["geometry"]
    channel=context["domain"]=="rigid_channel"
    x=np.asarray(p["given_state"] if given else p["observation"]["series"])
    if not given and x[-1,0]>context["cut_s"]:
        raise ValueError("future sample")
    fig,axes=plt.subplots(3,1,figsize=(10,7.6),layout="constrained")
    axes[0].set_title("Synthetic section  /  schematic, vertical exaggeration",loc="left")
    if channel:
        slope=g["horizontal_per_vertical"]
        bed_x=[0,12-.48*slope,12,12.24]
        bed_z=[0,0,.48,.48]
        axes[0].plot(bed_x,bed_z,color="#805b3d",lw=3)
        axes[0].plot([0,12-.18*slope],[.3,.3],color="#057f87",lw=2)
        axes[0].set(xlim=(0,12.6),ylim=(-.04,.58),ylabel="Elevation (m)",xlabel="Distance from inlet (m)")
        axes[0].axvline(9,ls=":",color="#774388")
    else:
        axes[0].hlines(g["level_m"],0,1000,color="#057f87",lw=2)
        axes[0].hlines(g["crest_m"],1000,1025,color="#805b3d",lw=3)
        axes[0].set(xlim=(0,1060),ylim=(4555,4573),ylabel="Elevation (m)",xlabel="Distance from entry (m)")
    units=["Rise (m)","Velocity (m/s)"]
    if channel and not given:
        units=["Rise (mm)","Unit flow (L/s/m)"]
    for j,ax in enumerate(axes[1:]):
        for i in range(1+j,x.shape[1],2):
            label=f"x = {2*(1+(i-1)//2)} m" if x.shape[1]>3 else ("x = 9 m" if channel else "dam front")
            ax.plot(x[:,0],x[:,i],".-",ms=3,lw=1.5,label=label)
        ax.set(ylabel=units[j],xlabel="Time (s)")
        ax.legend(loc="upper left",ncol=4,fontsize=8)
        ax.margins(y=.22)
    for ax in axes:
        ax.grid(alpha=.2)
    filename=p["request"]+".png"
    fig.savefig(directory/filename,dpi=110)
    plt.close(fig)
    return {k:v for k,v in p.items() if k not in ("given_state","observation")}|{
        "image":filename, "scenario":{k:v for k,v in p.get("observation",{}).items() if k!="series"}}


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("directory",type=Path)
    folder=ap.parse_args().directory
    folder.mkdir(exist_ok=True,parents=True)
    with (folder/"visual_requests.jsonl").open("w",encoding="utf8") as stream:
        for line in SOURCE.read_text(encoding="utf8").splitlines():
            stream.write(json.dumps(draw(json.loads(line),folder))+"\n")
