import math
import queue
import time
from typing import Dict, List

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import networkx as nx
from matplotlib.animation import FuncAnimation

STATE_COLORS = {
    "RELEASED": "#4CAF50",    # vert (en l'air/disponible)
    "WANTED": "#FF9800",      # orange (demande posée/en attente)
    "HELD": "#F44336",        # rouge (sur piste/section critique)
}

MSG_COLORS = {
    "REQUEST": "#1565C0",     # bleu
    "OK": "#2E7D32",          # vert foncé
    "TOKEN": "#FFD700",       # or (jeton)
}

def _drain_events(sim) -> List[dict]:
    events = []
    try:
        while True:
            events.append(sim.viz_events.get_nowait())
    except queue.Empty:
        pass
    events.sort(key=lambda e: e["t"])
    return events


def visualize(sim, title: str, save_path: str = None) -> None:
    events = _drain_events(sim)

    n = sim.num_processes

    # Define positions
    # Runway (CS) in the center (wait, planes are in the air...)
    pos = {}
    radius = 1.0
    for i in range(1, n + 1):
        angle = math.pi / 2 - 2 * math.pi * (i-1) / n
        pos[i] = (radius * math.cos(angle), radius * math.sin(angle))

    fig, ax = plt.subplots(figsize=(9, 8))
    fig.canvas.manager.set_window_title(title)

    def draw_frame(frame_idx: int) -> None:
        ax.clear()
        ax.set_xlim(-1.6, 1.6)
        ax.set_ylim(-1.6, 1.6)
        ax.set_aspect("equal")
        ax.axis("off")

        # Track local states up to frame_idx
        local_states = {i: "RELEASED" for i in range(1, n + 1)}
        tokens = {i: False for i in range(1, n + 1)}
        
        for ev in events[: frame_idx + 1]:
            if ev["kind"] == "state":
                local_states[ev["pid"]] = ev["state"]
            elif ev["kind"] == "token":
                tokens[ev["pid"]] = ev.get("has_token", False)

        count = sum(1 for ev in events[: frame_idx + 1] if ev["kind"] == "msg")

        # Dessiner la piste au centre
        piste = mpatches.Rectangle((-0.4, -0.2), 0.8, 0.4, color="gray", zorder=1)
        ax.add_patch(piste)
        ax.text(0, 0, "Piste\n(Section Critique)", ha="center", va="center", 
                color="white", fontweight="bold", zorder=2)

        for i in range(1, n + 1):
            x, y = pos[i]
            st = local_states[i]
            color = STATE_COLORS[st]
            
            # Plane node
            ax.scatter(x, y, s=2200, c=color, edgecolors="black", linewidths=2, zorder=3)
            
            label = f"VOL{i}"
            if tokens[i]:
                label += "\n[JETON]"
                
            ax.text(x, y, label, ha="center", va="center",
                    fontsize=11, fontweight="bold", zorder=4, color="black")

        if 0 <= frame_idx < len(events):
            ev = events[frame_idx]
            if ev["kind"] == "msg":
                s, r = ev["sender"], ev["receiver"]
                x1, y1 = pos[s]; x2, y2 = pos[r]
                color = MSG_COLORS.get(ev["type"], "purple")
                style = "-|>"
                
                arrow = mpatches.FancyArrowPatch(
                    (x1, y1), (x2, y2),
                    arrowstyle=style, mutation_scale=22,
                    color=color, linewidth=2.5, zorder=5,
                    connectionstyle="arc3,rad=0.15"
                )
                ax.add_patch(arrow)
                
                mx, my = (x1 + x2) / 2, (y1 + y2) / 2
                lbl = ev["type"]
                ax.text(mx, my + 0.07, lbl, color=color,
                        fontsize=9, fontweight="bold",
                        ha="center", zorder=6,
                        bbox=dict(boxstyle="round,pad=0.2", fc="white", ec=color, alpha=0.9))

        ax.set_title(f"{title}\nMessages échangés : {count}", fontsize=12)

        legend_items = [
            mpatches.Patch(color=STATE_COLORS["RELEASED"], label="En vol (Released)"),
            mpatches.Patch(color=STATE_COLORS["WANTED"], label="En attente (Wanted)"),
            mpatches.Patch(color=STATE_COLORS["HELD"], label="Atterri (Dans Section Critique)"),
        ]
        ax.legend(handles=legend_items, loc="upper right", fontsize=9)

    if not events:
        print("(Aucun événement à animer)")
        return

    anim = FuncAnimation(fig, draw_frame, frames=len(events),
                         interval=700, repeat=False)

    plt.tight_layout()
    plt.show()
