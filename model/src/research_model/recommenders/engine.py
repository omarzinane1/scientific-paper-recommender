import numpy as np
from scipy.optimize import root as solve
from scipy.special import expit


class RecommendationEngine:
    def __init__(self, X, theta, popularity, weights, strength):
        self.X = X.tocsr()
        self.theta = theta
        self.popularity = popularity
        self.weights = np.asarray(weights, dtype=float)
        self.strength = float(strength)

        self.prior = np.asarray(self.X @ theta[:-1]).ravel() + theta[-1]

        if self.strength <= 0 or not np.isclose(self.weights.sum(), 1) or (self.weights < 0).any():
            raise ValueError("Configuration invalide")

    def logits(self, answers):
        q = np.array(
            [r for r, v in answers.items() if v != "skip"],
            dtype=int,
        )

        if not len(q):
            return self.prior.copy()

        y = np.array(
            [answers[r] == "like" for r in q],
            dtype=float,
        )

        xq = self.X[q]
        K = (xq @ xq.T).toarray().astype(float) + 1

        base = self.prior[q]
        scale = len(q) * self.strength

        def residual(t):
            return t - base - K @ ((y - expit(t)) / scale)

        sol = solve(
            residual,
            base,
            jac=lambda t: np.eye(len(q)) + K * (expit(t) * (1 - expit(t)) / scale)[None, :],
            tol=1e-9,
        )

        if not np.isfinite(sol.x).all() or np.max(np.abs(residual(sol.x))) > 1e-6:
            raise RuntimeError("Personnalisation non convergente")

        a = (y - expit(sol.x)) / scale
        delta = np.asarray(xq.T @ a).ravel()

        return self.prior + np.asarray(self.X @ delta).ravel() + a.sum()

    def validate(self, answers):
        if any(
            not isinstance(r, (int, np.integer))
            or not 0 <= r < self.X.shape[0]
            or v not in ("like", "dislike", "skip")
            for r, v in answers.items()
        ):
            raise ValueError("Réponse invalide")

    def _excluded_rows(self, answers, excluded):
        rows = set(answers) | set(excluded)

        if any(not isinstance(r, (int, np.integer)) or not 0 <= r < self.X.shape[0] for r in rows):
            raise ValueError("Indice d'exclusion invalide")

        return rows

    def next_question(self, answers, budget=5, *, excluded=()):
        self.validate(answers)

        if not isinstance(budget, int) or not 0 <= budget <= 20:
            raise ValueError("Budget invalide")

        blocked = self._excluded_rows(answers, excluded)

        if len(answers) >= budget or len(blocked) >= self.X.shape[0]:
            return None

        # Information: normalized predictive entropy.
        p = np.clip(
            expit(self.logits(answers)),
            1e-12,
            1 - 1e-12,
        )

        entropy = -(p * np.log2(p) + (1 - p) * np.log2(1 - p))

        # Diversity: distance from previously answered articles.
        diversity = np.ones(len(p))

        for r in answers:
            sim = (self.X @ self.X[r].T).toarray().ravel()

            diversity = np.minimum(
                diversity,
                1 - (1 + np.clip(sim, -1, 1)) / 2,
            )

        # Hybrid active learning score.
        scores = (
            self.weights[0] * entropy
            + self.weights[1] * diversity
            + self.weights[2] * self.popularity
        )

        # Exclude answered and historical articles.
        scores[list(blocked)] = -np.inf

        return int(np.argmax(scores))

    def recommend(self, answers, k=10, *, excluded=()):
        self.validate(answers)

        if not isinstance(k, int) or k < 0:
            raise ValueError("k invalide")

        blocked = self._excluded_rows(answers, excluded)

        available = self.X.shape[0] - len(blocked)

        if k == 0 or available == 0:
            return []

        # Personalized prediction scores.
        z = self.logits(answers)

        # Exclude answered and historical articles.
        z[list(blocked)] = -np.inf

        # Stable ranking of available candidates.
        rows = np.argsort(
            -z,
            kind="stable",
        )[: min(k, available)]

        return [(int(r), float(expit(z[r]))) for r in rows]
