"""
Visualisation animée matplotlib + networkx.

Affiche :
  - Les processus (avions) disposés en cercle.
  - Couleurs selon l'état : ACTIVE (vert), LEADER (or), CANDIDATE (orange),
    DOWN (rouge avec X).
  - Flèches animées pour chaque message envoyé, avec étiquette
    (ELECTION / OK / COORDINATOR / HEARTBEAT...).
  - Compteur de messages en haut.

L'animation rejoue les événements collectés dans sim.viz_events APRÈS
la fin de la simulation : c'est plus stable et plus lisible que du
temps-réel pour une démo de TP.
"""

import math
import queue
import time
from typing import Dict, List

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import networkx as nx
from matplotlib.animation import FuncAnimation


STATE_COLORS = {
    "ACTIVE": "#4CAF50",      # vert
    "LEADER": "#FFD700",      # or
    "CANDIDATE": "#FF9800",   # orange
    "DOWN": "#9E9E9E",        # gris
}

MSG_COLORS = {
    "ELECTION": "#1565C0",
    "OK": "#2E7D32",
    "COORDINATOR": "#C62828",
    "HEARTBEAT": "#90A4AE",
    "RING_ELECTION": "#1565C0",
    "RING_COORDINATOR": "#C62828",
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


def visualize(sim, title: str, save_path: str = None,
              skip_heartbeats: bool = True) -> None:
    events = _drain_events(sim)
    if skip_heartbeats:
        events = [e for e in events
                  if not (e["kind"] == "msg" and e["type"] == "HEARTBEAT")]

    n = sim.num_processes

    # Position en cercle
    pos: Dict[int, tuple] = {}
    radius = 1.0
    for i in range(n):
        angle = math.pi / 2 - 2 * math.pi * i / n
        pos[i] = (radius * math.cos(angle), radius * math.sin(angle))

    fig, ax = plt.subplots(figsize=(9, 8))
    fig.canvas.manager.set_window_title(title)

    # États initiaux
    states: Dict[int, str] = {i: "ACTIVE" for i in range(n)}
    # On force l'état initial du leader si on le retrouve dans les events
    for ev in events:
        if ev["kind"] == "state":
            states[ev["pid"]] = ev["state"]
            break

    msg_count = 0
    leader = None

    def draw_frame(frame_idx: int) -> None:
        nonlocal msg_count, leader
        ax.clear()
        ax.set_xlim(-1.6, 1.6)
        ax.set_ylim(-1.6, 1.6)
        ax.set_aspect("equal")
        ax.axis("off")

        # Appliquer les events jusqu'à frame_idx
        local_states = {i: "ACTIVE" for i in range(n)}
        # Recalcule l'état initial leader
        for ev in events[: frame_idx + 1]:
            if ev["kind"] == "state":
                local_states[ev["pid"]] = ev["state"]
            elif ev["kind"] == "crash":
                local_states[ev["pid"]] = "DOWN"

        # Compter messages réels visibles jusqu'ici
        count = sum(1 for ev in events[: frame_idx + 1] if ev["kind"] == "msg")

        # Dessiner les nœuds
        for i in range(n):
            x, y = pos[i]
            st = local_states[i]
            color = STATE_COLORS[st]
            ax.scatter(x, y, s=2200, c=color, edgecolors="black",
                       linewidths=2, zorder=3)
            label = f"P{i}"
            if st == "LEADER":
                label += "\n♛"
            elif st == "DOWN":
                label = f"P{i}\n✗"
            ax.text(x, y, label, ha="center", va="center",
                    fontsize=11, fontweight="bold", zorder=4,
                    color="black" if st != "DOWN" else "white")

        # Dessiner les arêtes "anneau" en pointillé léger
        for i in range(n):
            j = (i + 1) % n
            x1, y1 = pos[i]; x2, y2 = pos[j]
            ax.plot([x1, x2], [y1, y2], color="lightgray",
                    linestyle="--", linewidth=1, zorder=1)

        # Dessiner le message courant (si frame est un message)
        if 0 <= frame_idx < len(events):
            ev = events[frame_idx]
            if ev["kind"] == "msg":
                s, r = ev["sender"], ev["receiver"]
                x1, y1 = pos[s]; x2, y2 = pos[r]
                color = MSG_COLORS.get(ev["type"], "purple")
                style = "-|>"
                lw = 2.5
                lstyle = "-"
                if ev.get("lost"):
                    color = "red"
                    lstyle = ":"
                arrow = mpatches.FancyArrowPatch(
                    (x1, y1), (x2, y2),
                    arrowstyle=style, mutation_scale=22,
                    color=color, linewidth=lw, linestyle=lstyle, zorder=5,
                    connectionstyle="arc3,rad=0.15",
                )
                ax.add_patch(arrow)
                # étiquette au milieu
                mx, my = (x1 + x2) / 2, (y1 + y2) / 2
                lbl = ev["type"]
                if ev.get("payload") is not None:
                    lbl += f"({ev['payload']})"
                ax.text(mx, my + 0.07, lbl, color=color,
                        fontsize=9, fontweight="bold",
                        ha="center", zorder=6,
                        bbox=dict(boxstyle="round,pad=0.2",
                                  fc="white", ec=color, alpha=0.9))

            elif ev["kind"] == "crash":
                pid = ev["pid"]
                x, y = pos[pid]
                ax.text(x, y - 0.25, "CRASH !", color="red",
                        fontsize=12, fontweight="bold", ha="center")

        # Identifier leader courant
        leader_now = next((i for i, s in local_states.items() if s == "LEADER"), None)

        # Titre + compteur
        sub = f"Messages échangés : {count}"
        if leader_now is not None:
            sub += f"   |   Leader : P{leader_now}"
        ax.set_title(f"{title}\n{sub}", fontsize=12)

        # Légende
        legend_items = [
            mpatches.Patch(color=STATE_COLORS["ACTIVE"], label="Actif"),
            mpatches.Patch(color=STATE_COLORS["LEADER"], label="Leader"),
            mpatches.Patch(color=STATE_COLORS["CANDIDATE"], label="Candidat"),
            mpatches.Patch(color=STATE_COLORS["DOWN"], label="En panne"),
        ]
        ax.legend(handles=legend_items, loc="upper left",
                  bbox_to_anchor=(1.02, 1), fontsize=9)

    if not events:
        print("(Aucun événement à animer)")
        return

    anim = FuncAnimation(fig, draw_frame, frames=len(events),
                         interval=700, repeat=False)

    if save_path:
        try:
            anim.save(save_path, writer="pillow", fps=2)
            print(f"Animation sauvegardée : {save_path}")
        except Exception as e:
            print(f"(Sauvegarde GIF impossible : {e})")

    plt.tight_layout()
    plt.show()
