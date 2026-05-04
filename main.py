import os
import sys
import subprocess

def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    
    print("\n" + "="*70)
    print("🌟 BIENVENUE DANS LE SIMULATEUR DE SYSTÈMES DISTRIBUÉS 🌟")
    print("="*70)
    
    while True:
        print("\nQue souhaitez-vous simuler ?")
        print("1. Exclusion Mutuelle (Contrôle Aérien : Ricart-Agrawala / Token Ring)")
        print("2. Élection d'un Leader (Algorithme Bully / Chang-Roberts avec Visu)")
        print("0. Quitter")
        
        try:
            choix = int(input("\nVotre choix : "))
            
            if choix == 0:
                print("À bientôt !")
                break
            elif choix == 1:
                print("\n-> Lancement du module d'Exclusion Mutuelle...\n")
                mutual_dir = os.path.join(base_dir, "mutual_exclusion_tp")
                # Using sys.executable to ensure we use the same Python interpreter
                subprocess.run([sys.executable, "main.py"], cwd=mutual_dir)
            elif choix == 2:
                print("\n-> Lancement du module d'Élection...\n")
                election_dir = os.path.join(base_dir, "election_tp")
                subprocess.run([sys.executable, "main.py"], cwd=election_dir)
            else:
                print("Choix invalide. Veuillez réessayer.")
                
        except ValueError:
            print("Entrée invalide. Veuillez entrer un nombre.")
        except KeyboardInterrupt:
            print("\nÀ bientôt !")
            break

if __name__ == "__main__":
    main()
