"""Hybrid recommendation engine supporting sparse and dense embeddings."""

import numpy as np
from scipy import sparse
from scipy.optimize import root as solve
from scipy.special import expit


class RecommendationEngine:
    def __init__(self, X, theta, popularity, weights, strength):
        if sparse.issparse(X):
            self.X = X.tocsr()
        elif isinstance(X, np.ndarray):
            self.X = X
        else:
            raise TypeError("Unsupported embedding matrix")

        self.theta = np.asarray(theta, dtype=float)
        self.popularity = np.asarray(popularity, dtype=float)
        self.weights = np.asarray(weights, dtype=float)
        self.strength = float(strength)

        if self.X.ndim != 2:
            raise ValueError("Invalid matrix dimensions")

        rows, features = self.X.shape

        if rows == 0 or features == 0:
            raise ValueError("Empty embedding matrix")

        if self.theta.shape != (features + 1,) or not np.isfinite(self.theta).all():
            raise ValueError("Invalid global prior")

        if (
            self.popularity.shape != (rows,)
            or not np.isfinite(self.popularity).all()
            or (self.popularity < 0).any()
            or (self.popularity > 1).any()
        ):
            raise ValueError("Invalid popularity")

        if (
            self.weights.shape != (3,)
            or not np.isfinite(self.weights).all()
            or not np.isclose(self.weights.sum(), 1)
            or (self.weights < 0).any()
            or not np.isfinite(self.strength)
            or self.strength <= 0
        ):
            raise ValueError("Invalid configuration")

        self.prior = np.asarray(self.X @ self.theta[:-1]).ravel() + self.theta[-1]

        if not np.isfinite(self.prior).all():
            raise ValueError("Invalid prior scores")

    @staticmethod
    def _to_dense(value):
        """Convert a matrix operation result to a NumPy array."""
        if sparse.issparse(value):
            return value.toarray()

        return np.asarray(value)

    def validate(self, answers):
        """Validate article rows and feedback values."""
        if any(
            not isinstance(r, (int, np.integer))
            or not 0 <= r < self.X.shape[0]
            or v not in ("like", "dislike", "skip")
            for r, v in answers.items()
        ):
            raise ValueError("Invalid feedback")

    def _excluded_rows(self, answers, excluded):
        """Combine answered and historically excluded articles."""
        rows = set(answers) | set(excluded)

        if any(not isinstance(r, (int, np.integer)) or not 0 <= r < self.X.shape[0] for r in rows):
            raise ValueError("Invalid exclusion index")

        return rows

    def logits(self, answers):
        """Compute personalized preference logits."""
        self.validate(answers)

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

        # Gram matrix with bias contribution.
        K = self._to_dense(xq @ xq.T).astype(float) + 1

        base = self.prior[q]
        scale = len(q) * self.strength

        def residual(t):
            return t - base - K @ ((y - expit(t)) / scale)

        def jacobian(t):
            p = expit(t)

            return np.eye(len(q)) + K * (p * (1 - p) / scale)[None, :]

        sol = solve(
            residual,
            base,
            jac=jacobian,
            tol=1e-9,
        )

        if not np.isfinite(sol.x).all() or np.max(np.abs(residual(sol.x))) > 1e-6:
            raise RuntimeError("Personalization did not converge")

        a = (y - expit(sol.x)) / scale

        delta = np.asarray(xq.T @ a).ravel()

        return self.prior + np.asarray(self.X @ delta).ravel() + a.sum()

    def next_question(self, answers, budget=5, *, excluded=()):
        """Select the next article using hybrid active learning."""
        self.validate(answers)

        if not isinstance(budget, int) or not 0 <= budget <= 20:
            raise ValueError("Invalid budget")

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

        # Diversity: minimum distance from previously asked articles.
        diversity = np.ones(len(p))

        for r in answers:
            sim = self._to_dense(self.X @ self.X[r].T).ravel()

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
        if blocked:
            scores[list(blocked)] = -np.inf

        return int(np.argmax(scores))

    def recommend(self, answers, k=10, *, excluded=()):
        """Rank available articles by personalized preference."""
        self.validate(answers)

        if not isinstance(k, int) or k < 0:
            raise ValueError("Invalid k")

        blocked = self._excluded_rows(answers, excluded)

        available = self.X.shape[0] - len(blocked)

        if k == 0 or available == 0:
            return []

        z = self.logits(answers)

        if blocked:
            z[list(blocked)] = -np.inf

        rows = np.argsort(
            -z,
            kind="stable",
        )[: min(k, available)]

        return [(int(r), float(expit(z[r]))) for r in rows]
