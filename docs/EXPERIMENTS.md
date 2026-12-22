# Résultats expérimentaux

354 613 articles alignés ; 774 088 évaluations explicites exploitables. Split par utilisateur : 9 346 entraînement, 2 003 validation, 2 003 test. Cohorte commune : 1 295 validation, 1 292 test. Budgets 0, 3, 5, 10, 20 ; graines 42, 43, 44. Métrique principale NDCG@10. Les hyperparamètres sont sélectionnés sur validation.

MiniLM hybride contraint : α=0,50, β=0,25, γ=0,25, λ=0,01. TF-IDF et MiniLM sont les représentations principales ; GTE-Large et SPECTER2 restent des pilotes techniques.

À budget 20, NDCG@10 du modèle hybride contraint : environ 0,81786 (TF-IDF) et 0,84475 (MiniLM). Gain apparié environ 0,02690, IC bootstrap nominal à 95 % [0,02084 ; 0,03323]. Les résultats favorisent MiniLM dans ce protocole, mais ne démontrent pas la supériorité de chaque composante hybride ni de l’hybride sur toutes les baselines.

## Limites

Simulation sur labels connus, cohorte sélectionnée, test réutilisé après exploration, intervalles sans correction de multiplicité, popularité comme proxy d’answerability, snapshots arXiv différents et égalité des textes non vérifiée. La qualité en ligne sur le catalogue entier n’est pas établie. Les mesures de latence ponctuelles ne sont pas des benchmarks de charge.

## Validation logicielle

Les validations historiques incluent 168 tests ML locaux réussis et 5 tests Docker spécifiques réussis lors d’une exécution antérieure, 47 tests backend dont 6 de concurrence PostgreSQL, et des tests frontend. Deux tests de scripts Linux ont échoué sous Windows ; la reconstruction Docker CPU a rencontré une erreur de snapshot. Les suites complètes sur une image neuve et le statut CI distant restent à confirmer. Les tests logiciels ne prouvent pas la validité scientifique.
