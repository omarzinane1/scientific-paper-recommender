# Calcul hors ligne sur Kaggle

Les notebooks 04, 07 et 19 couvrent métadonnées, pilotes GPU et MiniLM complet. Utiliser uniquement les métadonnées arXiv autorisées ; ne pas transférer les interactions Scholar Inbox ni les identifiants utilisateur. Vérifier les droits et la confidentialité des notebooks.

Le run MiniLM complet historique a utilisé deux T4, 331 fragments Parquet, 3 306 384 articles, environ 91 minutes. Les fragments contiennent arxiv_id et embedding float32 de dimension 384. Les archives de transfert et manifestes doivent être vérifiés par SHA-256 avant extraction. Le notebook 20 réalise l’alignement local sur l’index TF-IDF : 354 613 articles, couverture 100 %. Le snapshot diffère du snapshot de jointure initial ; ne pas prétendre que les textes sont identiques.

Ne pas publier les archives ou bundles sans vérification des licences. Les chemins et versions exactes figurent dans les manifestes et [le guide de reproductibilité](../../../docs/REPRODUCIBILITY.md).
