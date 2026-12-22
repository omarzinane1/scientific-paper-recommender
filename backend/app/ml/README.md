# Adaptateur ML

HybridRecommender charge les artefacts via research_model.embeddings.loader et délègue le calcul à RecommendationEngine. Il mappe les identifiants arXiv vers les lignes, ignore les identifiants inconnus et transmet les exclusions historiques. Le runtime sélectionne mock ou hybrid via RECOMMENDER_MODE et MODEL_ARTIFACT_PATH. Les versions sont issues des manifestes, pas d’un libellé fixe.

MiniLM : 354613 × 384, dense_npy, mmap lecture seule. TF-IDF : 354613 × 30000, sparse_csr. Les deux sont pris en charge par le même moteur. Les bundles sont vérifiés avant utilisation. Le démarrage hybride exige la présence des articles correspondants en base. Les recommandations ne nécessitent pas de téléchargement du modèle Transformer à l’exécution.

Voir [reproductibilité](../../../docs/REPRODUCIBILITY.md) et [démarrage](../../../docs/QUICKSTART.md). Les tests de concurrence en mock ne remplacent pas un test de charge MiniLM.
