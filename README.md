# TP Exclusion Mutuelle - Le Contrôle Aérien ✈️

## Introduction (Le Contexte)
Pour illustrer de manière concrète le problème de l'exclusion mutuelle, ce projet met en scène **le contrôle aérien d'un aéroport**. 
Imaginez trois avions de ligne (Vol-1, Vol-2, Vol-3) arrivant près d'un aéroport qui ne possède qu'une **unique piste d'atterrissage** (La Section Critique).
* Si deux avions tentent d'atterrir en même temps, c'est la catastrophe ! 
* Les avions (les processus) doivent donc communiquer entre eux par radio (les échanges de messages) pour déterminer qui a le droit d'utiliser la piste en toute sécurité.

Pour résoudre ce problème de synchronisation, nous avons implémenté deux algorithmes classiques :
1. **Algorithme de Ricart-Agrawala (Négociation et Permissions)** : Les pilotes diffusent une demande à tous les autres vols. Chaque demande est horodatée. Un pilote ne peut amorcer sa descente que s'il a reçu l'approbation de *tous* les autres. Si un autre pilote est déjà sur la piste ou s'il a demandé l'accès en premier (horodatage plus ancien), il fera "patienter" la réponse.
2. **Algorithme de l'Anneau à Jeton (Token Ring / Tour de Contrôle)** : Les avions volent en cercle (un anneau logique). Il existe un unique "Jeton Virtuel" symbolisant l'autorisation d'atterrir. Ce jeton passe sans cesse du Vol-1, au Vol-2, au Vol-3. Un avion ne peut atterrir que lorsqu'il reçoit et conserve temporairement le jeton.

## Installation et Exécution
Ce projet fonctionne entièrement avec Python 3.11+ en utilisant la bibliothèque standard.

Pour lancer le simulateur et les tests :
```bash
cd d:/igl1/tp-SimulationAlgoRep/mutual_exclusion_tp/
python main.py
```
Une fois lancé, vous verrez un menu interactif dans la console vous invitant à sélectionner :
1. L'**Algorithme** (Ricart-Agrawala ou Token Ring)
2. Le **Scénario de Trafic** à simuler

## Scénarios Implémentés
Nous avons implémenté trois scénarios de test pour observer comment le trafic est géré sous différentes contraintes :

1. **Approche Simultanée (Trafic dense) :** Les trois avions arrivent et demandent la piste presque en même temps. 
   - Observez comment Ricart-Agrawala résout les égalités grâce aux horloges logiques pour décider qui atterrit en premier.
   - Observez comment le Token Ring fait simplement tourner le jeton en patientant.
2. **Approche Séquentielle (Trafic fluide) :** Un avion atterrit tranquillement, libère la piste, puis un autre fait sa demande bien plus tard. 
   - Simule un ciel dégagé pour observer le fonctionnement de base.
3. **Atterrissages répétés (Entraînement) :** Chaque avion effectue la boucle "Atterrissage - Décollage - Demande d'atterrissage" 3 fois de suite, avec de courtes pauses de vol. 
   - Dans Ricart-Agrawala, observez la saturation radio (beaucoup de messages échangés !).
   - Dans le Token Ring, remarquez que l'anneau continue de tourner silencieusement, mais induit un petit délai structurel, même quand la piste est vide.

## Sortie Console & Journalisation
La sortie console vous plonge dans la peau d'un aiguilleur du ciel. Le terminal est codé par couleur via `logging.Formatter` :
* **[VOL1]**, **[VOL2]**, **[VOL3]** : Affichent les messages radios envoyés ou reçus, ainsi que la mise en attente (Defer) des requêtes.
* **[PISTE]** : (En Rouge) S'affiche chaque fois qu'un avion pose ses roues (Entrée en section critique) et dégage la piste (Sortie).
* **[SIMULATEUR]** : Affiche les moments où la simulation globale démarre ou s'arrête.

À la fin de l'exécution d'un scénario, le système calcule et édite un rapport :
1. Le nombre Total de **Messages Radio Échangés** (Overhead réseau).
2. Le **Temps d'attente Moyen** passé en l'air avant l'autorisation.
3. Le **Temps d'attente Maximal** subi.
