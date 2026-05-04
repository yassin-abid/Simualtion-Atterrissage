import time
import threading
from simulator import Simulator
from ricart_agrawala import RicartAgrawalaProcess
from token_ring import TokenRingProcess
from utils import logger
from message import Message, MessageType
import visualizer

def run_scenario_1_concurrent(simulator):
    """Scenario 1: Normal concurrent access - all 3 processes request almost at the same time."""
    threads = []
    for i in range(1, simulator.num_processes + 1):
        t = threading.Thread(target=simulator.processes[i].request_access)
        threads.append(t)
        t.start()
        time.sleep(0.01) # Ensure non-determinism but very close
    
    for t in threads:
        t.join()

def run_scenario_2_sequential(simulator):
    """Scenario 2: Sequential access - processes request one after another."""
    for i in range(1, simulator.num_processes + 1):
        simulator.processes[i].request_access()
        time.sleep(0.5)

def run_scenario_3_repeated(simulator):
    """Scenario 3: Repeated requests - each process makes multiple requests."""
    def repeated_request(process):
        for _ in range(3):
            process.request_access()
            time.sleep(0.5)

    threads = []
    for i in range(1, simulator.num_processes + 1):
        t = threading.Thread(target=repeated_request, args=(simulator.processes[i],))
        threads.append(t)
        t.start()
    
    for t in threads:
        t.join()

def run_simulation(algo_choice: int, scenario_choice: int):
    simulator = Simulator(num_processes=3)
    
    if algo_choice == 1:
        algo_name = "Ricart-Agrawala (Priorité par Horodatage)"
        for i in range(1, 4):
            process = RicartAgrawalaProcess(i, 3, simulator.queues[i], simulator)
            simulator.register_process(process)
    else:
        algo_name = "Token Ring (Jeton de la Tour de Contrôle)"
        for i in range(1, 4):
            # Process 1 initially holds the token
            has_token = (i == 1)
            process = TokenRingProcess(i, 3, simulator.queues[i], simulator, has_token)
            simulator.register_process(process)

    simulator.start()
    time.sleep(0.5) # Let processes initialize
    
    scenarios = {
        1: ("Approche simultanée (Trafic dense)", run_scenario_1_concurrent),
        2: ("Approche séquentielle (Trafic fluide)", run_scenario_2_sequential),
        3: ("Atterrissages répétés (Entraînement des pilotes)", run_scenario_3_repeated),
    }
    
    desc, scenario_func = scenarios[scenario_choice]
    logger.info(f"\n{'='*50}\nDébut du Scénario : {algo_name} - {desc}\n{'='*50}", extra={'is_sim': True})
    
    # Run the chosen scenario
    scenario_func(simulator)
    
    time.sleep(1) # Let ongoing messages settle
    simulator.stop()
    
    print("\n--- RÉSULTATS DU CONTRÔLE AÉRIEN ---")
    print(f"Algorithme utilisé      : {algo_name}")
    print(f"Scénario                : {desc}")
    print(f"Messages Radio Échangés : {simulator.stats.total_messages}")
    print(f"Temps d'attente Moyen   : {simulator.stats.get_average_wait():.4f} secondes")
    print(f"Temps d'attente Maximal : {simulator.stats.get_max_wait():.4f} secondes\n")
    
    print("Génération de l'animation visuelle en cours...")
    visualizer.visualize(simulator, f"Exclusion Mutuelle : {algo_name}")

if __name__ == "__main__":
    print("\n" + "="*70)
    print("✈️  BIENVENUE DANS LE SIMULATEUR DE CONTRÔLE AÉRIEN ✈️")
    print("="*70)
    print("Le chaos règne dans le ciel ! Trois avions commerciaux (VOL1, VOL2 et VOL3)")
    print("approchent de notre aéroport.")
    print("Problème : à cause d'une violente tempête, une seule piste d'atterrissage")
    print("est ouverte (c'est notre Section Critique).")
    print("Si deux avions tentent de se poser en même temps, c'est la collision assurée !")
    print("Votre mission : Observer comment nos algorithmes de synchronisation")
    print("(Exclusion Mutuelle) coordonnent leur approche en toute sécurité.")
    print("="*70)
    
    while True:
        print("\nSélectionnez un algorithme de contrôle aérien :")
        print("1. Ricart-Agrawala (Négociation par Horodatage)")
        print("2. Token Ring (Jeton Tour de Contrôle)")
        print("0. Quitter")
        try:
            algo = int(input("Choix : "))
            if algo == 0: break
            if algo not in [1, 2]: continue
            
            print("\nSélectionnez un scénario de trafic :")
            print("1. Approche simultanée (Les 3 vols arrivent presque en même temps)")
            print("2. Approche séquentielle (Un atterrissage est terminé avant la demande suivante)")
            print("3. Atterrissages répétés (Chaque vol demande l'atterrissage 3 fois)")
            scenario = int(input("Choix : "))
            if scenario not in [1, 2, 3]: continue
            
            run_simulation(algo, scenario)
            input("\nAppuyez sur Entrée pour revenir au menu...")
        except ValueError:
            print("Saisie invalide.")
