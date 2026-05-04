"""
Point d'entrée du TP Partie 2 : Élection de leader

Algorithmes implémentés :
  1) Bully (Garcia-Molina)
  2) Ring election (Chang & Roberts)

Scénario :
  Un escadron de N avions vole en formation. L'avion de plus haut ID
  (PN-1) est le leader (commandant). Au bout de quelques secondes, il
  tombe en panne -> les survivants doivent élire un nouveau leader.
"""

import argparse
import time

from bully import BullyProcess
from ring_election import RingElectionProcess
from simulator import Simulator
from utils import setup_logger, log
from visualizer import visualize


def banner(logger, txt: str) -> None:
    log(logger, "SIM", "=" * 60)
    log(logger, "SIM", txt)
    log(logger, "SIM", "=" * 60)


def run_bully(num_processes: int, crash_after: float, show_viz: bool) -> None:
    logger = setup_logger()
    banner(logger, f"Algorithme BULLY  |  {num_processes} avions  |  panne du leader à t={crash_after}s")

    sim = Simulator(num_processes, logger)
    leader_id = num_processes - 1  # plus grand ID = leader initial

    for pid in range(num_processes):
        p = BullyProcess(pid, sim, is_leader=(pid == leader_id))
        sim.register(p)

    log(logger, "SIM", f"Leader initial : P{leader_id}")
    sim.start_all()

    # Laisse tourner les heartbeats puis on tue le leader
    time.sleep(crash_after)
    sim.kill_process(leader_id)

    # Laisse le temps à l'élection de se dérouler
    time.sleep(4.0)

    sim.stop_all()
    print()
    log(logger, "SIM", sim.stats.summary())

    if show_viz:
        visualize(sim, "Bully Algorithm — Élection après panne du leader")


def run_ring(num_processes: int, crash_after: float, show_viz: bool) -> None:
    logger = setup_logger()
    banner(logger, f"Algorithme RING ELECTION  |  {num_processes} avions  |  panne du leader à t={crash_after}s")

    sim = Simulator(num_processes, logger)
    leader_id = num_processes - 1

    for pid in range(num_processes):
        p = RingElectionProcess(pid, sim, is_leader=(pid == leader_id))
        sim.register(p)

    log(logger, "SIM", f"Leader initial : P{leader_id}")
    log(logger, "SIM", f"Topologie en anneau : 0 -> 1 -> ... -> {num_processes-1} -> 0")
    sim.start_all()

    time.sleep(crash_after)
    sim.kill_process(leader_id)

    time.sleep(5.0)

    sim.stop_all()
    print()
    log(logger, "SIM", sim.stats.summary())

    if show_viz:
        visualize(sim, "Ring Election (Chang-Roberts) — Élection après panne du leader")


def menu() -> None:
    print("""
============================================================
    TP Algorithmes répartis  -  Partie 2 : Élection
============================================================
1) Bully Algorithm
2) Ring Election (Chang-Roberts)
3) Comparer les deux (sans visualisation)
0) Quitter
""")
    choice = input("Choix : ").strip()
    if choice == "1":
        n = int(input("Nombre d'avions [5] : ") or "5")
        run_bully(n, crash_after=2.0, show_viz=True)
    elif choice == "2":
        n = int(input("Nombre d'avions [5] : ") or "5")
        run_ring(n, crash_after=2.0, show_viz=True)
    elif choice == "3":
        n = int(input("Nombre d'avions [5] : ") or "5")
        run_bully(n, crash_after=2.0, show_viz=False)
        print()
        run_ring(n, crash_after=2.0, show_viz=False)
    else:
        return


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--algo", choices=["bully", "ring", "menu"],
                        default="menu", help="algorithme à lancer")
    parser.add_argument("-n", "--num", type=int, default=5,
                        help="nombre de processus (avions)")
    parser.add_argument("--no-viz", action="store_true",
                        help="désactive la visualisation graphique")
    parser.add_argument("--crash-after", type=float, default=2.0,
                        help="délai avant la panne du leader (s)")
    args = parser.parse_args()

    if args.algo == "menu":
        menu()
    elif args.algo == "bully":
        run_bully(args.num, args.crash_after, not args.no_viz)
    elif args.algo == "ring":
        run_ring(args.num, args.crash_after, not args.no_viz)


if __name__ == "__main__":
    main()
