# TP Partie 2 — Algorithmes d'élection

Implémentation Python des algorithmes **Bully** et **Ring election (Chang-Roberts)**
avec visualisation animée (matplotlib + networkx).

## Scénario

N avions volent en formation. Le plus haut ID est le leader. À t=2s, il tombe
en panne ; les survivants doivent élire un nouveau leader.

## Installation

```
pip install matplotlib networkx
```

## Lancer

Menu interactif :
```
python main.py
```

Direct (sans visu) :
```
python main.py --algo bully -n 5 --no-viz
python main.py --algo ring  -n 6 --no-viz
```

## Fichiers

| Fichier | Rôle |
|---|---|
| `message.py`        | Types de messages (HEARTBEAT, ELECTION, OK, COORDINATOR, RING_*) |
| `simulator.py`      | Files de messages, broadcast, injection de panne |
| `utils.py`          | Logger coloré + statistiques |
| `bully.py`          | Algorithme Bully |
| `ring_election.py`  | Algorithme en anneau (Chang-Roberts) |
| `visualizer.py`     | Animation matplotlib des événements |
| `main.py`           | Menu / scénarios |

## Couleurs visualisation

- **Vert** = avion actif
- **Or (♛)** = leader
- **Orange** = candidat (élection en cours)
- **Gris (✗)** = en panne
- Flèches : ELECTION (bleu), OK (vert), COORDINATOR (rouge), HEARTBEAT (gris)
